"""数据采集器 — 爬取多源金融数据"""

import asyncio
import hashlib
from datetime import datetime
from typing import Optional

import aiohttp
import httpx
from bs4 import BeautifulSoup

from app.core.config import get_settings

settings = get_settings()


class DataFetcher:
    """多源金融数据采集器"""

    def __init__(self):
        self.proxy = settings.proxy_url if settings.use_proxy else None
        self.timeout = settings.request_timeout

    def _get_client_kwargs(self, use_proxy: bool = False) -> dict:
        kwargs = {"timeout": self.timeout}
        # use_proxy参数优先：传True就用，不管全局开关
        proxy = self.proxy if use_proxy else (self.proxy if settings.use_proxy else None)
        if use_proxy:
            proxy = settings.proxy_url  # 直接读配置，绕过全局开关
        if proxy:
            kwargs["proxy"] = proxy
        return kwargs

    async def fetch_webpage(
        self, url: str, use_proxy: bool = False, headers: dict | None = None
    ) -> str:
        """获取网页内容"""
        default_headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            ),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        }
        if headers:
            default_headers.update(headers)

        async with httpx.AsyncClient(**self._get_client_kwargs(use_proxy)) as client:
            response = await client.get(url, headers=default_headers, follow_redirects=True)
            response.raise_for_status()
            return response.text

    async def fetch_json(
        self, url: str, use_proxy: bool = False, headers: dict | None = None, params: dict | None = None
    ) -> dict:
        """获取 JSON API 数据 (带重试)"""
        import asyncio
        default_headers = {"Accept": "application/json"}
        if headers:
            default_headers.update(headers)

        last_err = None
        for attempt in range(3):
            try:
                async with httpx.AsyncClient(**self._get_client_kwargs(use_proxy)) as client:
                    response = await client.get(url, headers=default_headers, params=params)
                    if response.status_code == 429:
                        await asyncio.sleep(3 * (attempt + 1))  # 限流后退
                        continue
                    response.raise_for_status()
                    return response.json()
            except Exception as e:
                last_err = e
                if attempt < 2:
                    await asyncio.sleep(2)
        raise last_err or RuntimeError("Max retries exceeded")

    async def fetch_sina_realtime(self, symbol: str) -> dict:
        """获取新浪实时行情 - symbol格式: sh600000 或 sz000001"""
        url = f"https://hq.sinajs.cn/list={symbol}"
        text = await self.fetch_webpage(url, headers={
            "Referer": "https://finance.sina.com.cn",
        })

        # 解析新浪数据格式
        try:
            data_str = text.split('"')[1]
            parts = data_str.split(",")
            if len(parts) < 30:
                return {"error": "数据格式异常"}

            return {
                "name": parts[0],
                "open": float(parts[1]),
                "prev_close": float(parts[2]),
                "price": float(parts[3]),
                "high": float(parts[4]),
                "low": float(parts[5]),
                "volume": int(parts[8]),
                "amount": float(parts[9]),
                "change": round(float(parts[3]) - float(parts[2]), 3),
                "change_pct": round((float(parts[3]) - float(parts[2])) / float(parts[2]) * 100, 2),
                "date": parts[30],
                "time": parts[31],
            }
        except (IndexError, ValueError) as e:
            return {"error": f"解析失败: {str(e)}", "raw": text[:200]}

    async def search_eastmoney_news(self, keyword: str, limit: int = 10) -> list[dict]:
        """搜索东方财富新闻"""
        url = f"https://search-api-web.eastmoney.com/search/jsonp"
        params = {
            "cb": "jQuery",
            "param": '{"uid":"","keyword":"%s","type":["cmsArticleWebOld"],"client":"web","clientType":"web","clientVersion":"curr","param":{"cmsArticleWebOld":{"searchScope":"default","sort":"default","pageIndex":1,"pageSize":%d}}}' % (keyword, limit),
        }

        try:
            async with httpx.AsyncClient(**self._get_client_kwargs()) as client:
                response = await client.get(url, params=params)
                text = response.text
                # 去掉 JSONP 回调
                import json

                json_str = text[text.find("(") + 1 : text.rfind(")")]
                data = json.loads(json_str)
                articles = data.get("result", {}).get("cmsArticleWebOld", {}).get("Data", [])
                return [
                    {
                        "title": a.get("Title", ""),
                        "url": a.get("Url", ""),
                        "date": a.get("Date", ""),
                        "summary": a.get("Content", "")[:200],
                    }
                    for a in articles
                ]
        except Exception as e:
            return [{"error": f"新闻搜索失败: {str(e)}"}]

    async def fetch_yahoo_finance(self, symbol: str) -> dict:
        """获取 Yahoo Finance 行情+估值 (需代理)"""
        # 并发获取行情和估值
        chart_url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
        quote_url = f"https://query1.finance.yahoo.com/v7/finance/quote?symbols={symbol}"
        chart_params = {"range": "3mo", "interval": "1d"}

        try:
            # 并发两个请求
            import asyncio
            chart_task = self.fetch_json(chart_url, use_proxy=True, params=chart_params)
            quote_task = self.fetch_json(quote_url, use_proxy=True)

            chart_data, quote_data = await asyncio.gather(chart_task, quote_task, return_exceptions=True)

            if isinstance(chart_data, Exception):
                return {"error": f"Yahoo访问失败(需代理 {self.proxy}): {chart_data}"}

            # 解析行情
            result = chart_data["chart"]["result"][0]
            meta = result["meta"]
            quotes = result["indicators"]["quote"][0]
            timestamp = result["timestamp"]

            # 解析估值数据
            valuation = {}
            if not isinstance(quote_data, Exception):
                try:
                    qr = quote_data["quoteResponse"]["result"][0]
                    valuation = {
                        "name": qr.get("shortName", qr.get("longName", "")),
                        "pe_ttm": str(qr.get("trailingPE", "")),
                        "pe_forward": str(qr.get("forwardPE", "")),
                        "pb": str(qr.get("priceToBook", "")),
                        "market_cap": str(qr.get("marketCap", "")),
                        "52w_high": qr.get("fiftyTwoWeekHigh"),
                        "52w_low": qr.get("fiftyTwoWeekLow"),
                        "avg_volume": qr.get("averageDailyVolume3Month"),
                        "eps_ttm": str(qr.get("epsTrailingTwelveMonths", "")),
                        "dividend_yield": str(qr.get("dividendYield", "")),
                        "sector": qr.get("sector", ""),
                        "industry": qr.get("industry", ""),
                    }
                except (KeyError, IndexError):
                    pass

            return {
                "name": valuation.get("name", symbol),
                "symbol": meta["symbol"],
                "currency": meta.get("currency", "USD"),
                "price": meta.get("regularMarketPrice"),
                "previous_close": meta.get("previousClose"),
                "high": meta.get("regularMarketDayHigh"),
                "low": meta.get("regularMarketDayLow"),
                "volume": meta.get("regularMarketVolume"),
                **valuation,
                "history": [
                    {
                        "date": datetime.fromtimestamp(ts).strftime("%Y-%m-%d"),
                        "open": quotes["open"][i] if quotes["open"][i] is not None else 0,
                        "high": quotes["high"][i] if quotes["high"][i] is not None else 0,
                        "low": quotes["low"][i] if quotes["low"][i] is not None else 0,
                        "close": quotes["close"][i] if quotes["close"][i] is not None else 0,
                        "volume": quotes["volume"][i] if quotes["volume"][i] is not None else 0,
                    }
                    for i, ts in enumerate(timestamp)
                ],
            }
        except Exception as e:
            return {"error": f"Yahoo Finance 数据获取失败(需代理 {self.proxy}): {str(e)}"}

    # ─── akshare 财务数据 (同步库，用线程池异步化) ───

    @staticmethod
    def _retry_akshare(func, *args, max_retries=2, **kwargs):
        """带重试的 akshare 调用，处理连接重置"""
        import time
        last_err = None
        for attempt in range(max_retries + 1):
            try:
                if attempt > 0:
                    time.sleep(2 * attempt)  # 递增等待
                return func(*args, **kwargs)
            except Exception as e:
                last_err = e
                if attempt < max_retries:
                    continue
        raise last_err

    async def _fetch_valuation_eastmoney(self, symbol: str) -> dict:
        """通过东方财富HTTP API直接获取估值数据"""
        try:
            code = symbol.zfill(6)
            secid = f"1.{code}" if code.startswith("6") else f"0.{code}"
            url = "https://push2.eastmoney.com/api/qt/stock/get"
            params = {
                "secid": secid,
                "fields": "f43,f44,f45,f46,f47,f48,f50,f57,f58,f60,f100,f115,f116,f117,f162,f167,f168,f169,f170",
            }
            async with httpx.AsyncClient(timeout=15) as client:
                resp = await client.get(url, params=params)
                d = resp.json().get("data", {})

            if not d:
                return {"error": "东方财富估值数据为空"}

            return {
                "company_name": d.get("f58", ""),
                "price": d.get("f43", 0) / 100 if d.get("f43") else 0,
                "pe_dynamic": str(d.get("f162", "")),
                "pe_ttm": str(d.get("f115", "")),
                "pb": str(d.get("f167", "")),
                "total_market_value": str(d.get("f116", "")),
                "circulating_market_value": str(d.get("f117", "")),
                "high": d.get("f44", 0) / 100 if d.get("f44") else 0,
                "low": d.get("f45", 0) / 100 if d.get("f45") else 0,
                "volume": d.get("f47", 0),
                "amount": d.get("f48", 0),
                "change_pct": d.get("f170", 0) / 100 if d.get("f170") else 0,
            }
        except Exception as e:
            return {"error": f"东方财富估值获取失败: {str(e)}"}

    async def fetch_financial_indicators(self, symbol: str) -> dict:
        """获取A股核心财务指标 — PE/PB/市值等"""
        # 1. 东方财富 HTTP (快)
        result = await self._fetch_valuation_eastmoney(symbol)
        if "error" not in result and result.get("company_name"):
            return result
        # 2. akshare
        akshare_result = await asyncio.to_thread(self._sync_fetch_indicators, symbol)
        if "error" not in akshare_result:
            return akshare_result
        # 3. 如果都失败了但有EM数据，返回部分结果
        if "error" not in result:
            return result
        return akshare_result

    def _sync_fetch_indicators(self, symbol: str) -> dict:
        """同步获取财务指标 (在 thread pool 中运行)"""
        try:
            import akshare as ak

            code = symbol.zfill(6)

            # 获取个股信息
            info = self._retry_akshare(ak.stock_individual_info_em, symbol=code)
            info_dict = {}
            if hasattr(info, 'iloc'):
                for _, row in info.iterrows():
                    info_dict[str(row['item'])] = str(row['value'])

            # 获取估值指标 (PE/PB) — 使用 stock_zh_valuation_baidu
            latest = None
            try:
                valuation = self._retry_akshare(ak.stock_zh_valuation_baidu, symbol=code)
                if valuation is not None and len(valuation) > 0:
                    import pandas as pd
                    # valuation 返回 DataFrame，取最新一行
                    latest_row = valuation.iloc[-1]
                    pe_val = latest_row.get("pe", latest_row.get("市盈率", ""))
                    pb_val = latest_row.get("pb", latest_row.get("市净率", ""))
                    latest = pd.Series({"pe": pe_val, "pb": pb_val, "pe_ttm": pe_val})
            except Exception:
                pass

            # 备选：从 stock_individual_info_em 获取 PE/PB
            if latest is None:
                try:
                    em_info = self._retry_akshare(ak.stock_individual_info_em, symbol=code)
                    if hasattr(em_info, 'iloc'):
                        info_d = {}
                        for _, row in em_info.iterrows():
                            info_d[str(row['item'])] = str(row['value'])
                        pe_val = info_d.get("市盈率-动态", "")
                        pb_val = info_d.get("市净率", "")
                        if pe_val or pb_val:
                            import pandas as pd
                            latest = pd.Series({"pe": pe_val, "pb": pb_val, "pe_ttm": pe_val})
                except Exception:
                    pass

            # 构建结果
            result = {
                "company_name": info_dict.get("股票简称", ""),
                "industry": info_dict.get("行业", ""),
                "total_market_value": info_dict.get("总市值", ""),
                "circulating_market_value": info_dict.get("流通市值", ""),
                "total_shares": info_dict.get("总股本", ""),
                "pe_dynamic": str(latest["pe"]) if latest is not None and "pe" in latest.index else "",
                "pb": str(latest["pb"]) if latest is not None and "pb" in latest.index else "",
                "pe_ttm": str(latest["pe_ttm"]) if latest is not None and "pe_ttm" in latest.index else "",
            }

            # 获取历年PE/PB分位数
            if latest is not None:
                try:
                    pe_values = indicator["pe"].dropna()
                    result["pe_current"] = float(latest["pe"]) if "pe" in latest.index else None
                    result["pe_min_5y"] = float(pe_values.tail(250).min()) if len(pe_values) >= 250 else float(pe_values.min())
                    result["pe_max_5y"] = float(pe_values.tail(250).max()) if len(pe_values) >= 250 else float(pe_values.max())
                    result["pe_percentile"] = round(
                        (pe_values.tail(250) < result["pe_current"]).sum() / min(len(pe_values), 250) * 100, 1
                    ) if result["pe_current"] else ""
                except Exception:
                    pass

            return result

        except Exception as e:
            return {"error": f"akshare指标获取失败: {str(e)}"}

    async def fetch_historical_prices(self, symbol: str, days: int = 60, market: str = "a") -> dict:
        """获取历史K线数据"""
        if market == "us":
            return await asyncio.to_thread(self._sync_fetch_us_history, symbol, days)

        code = symbol.zfill(6)
        if code.startswith(("6", "9")):
            sina_symbol = f"sh{code}"
        else:
            sina_symbol = f"sz{code}"

        # 1. 新浪K线
        result = await self._fetch_history_sina(sina_symbol, days)
        if "error" not in result:
            return result
        # 2. 东方财富 HTTP
        result = await self._fetch_history_eastmoney(symbol, days)
        if "error" not in result:
            return result
        # 3. akshare
        return await asyncio.to_thread(self._sync_fetch_history, symbol, days)

    def _sync_fetch_us_history(self, symbol: str, days: int = 60) -> dict:
        """美股历史K线 — akshare"""
        try:
            import akshare as ak
            import numpy as np
            from datetime import datetime, timedelta

            end = datetime.now().strftime("%Y%m%d")
            start = (datetime.now() - timedelta(days=days + 30)).strftime("%Y%m%d")

            df = self._retry_akshare(ak.stock_us_hist, symbol=symbol, period="daily",
                                     start_date=start, end_date=end, adjust="qfq")

            if df is None or len(df) == 0:
                return {"error": "美股无历史数据"}

            recent = df.tail(days)
            dates = recent["日期"].tolist() if "日期" in recent.columns else []
            opens = recent["开盘"].tolist() if "开盘" in recent.columns else []
            highs = recent["最高"].tolist() if "最高" in recent.columns else []
            lows = recent["最低"].tolist() if "最低" in recent.columns else []
            closes = recent["收盘"].tolist() if "收盘" in recent.columns else []
            volumes = recent["成交量"].tolist() if "成交量" in recent.columns else []

            closes_arr = np.array(closes, dtype=float)
            n = len(closes_arr)

            ma5 = float(np.mean(closes_arr[-5:])) if n >= 5 else None
            ma10 = float(np.mean(closes_arr[-10:])) if n >= 10 else None
            ma20 = float(np.mean(closes_arr[-20:])) if n >= 20 else None

            return {
                "dates": dates, "opens": opens, "highs": highs, "lows": lows,
                "closes": closes, "volumes": volumes,
                "latest_close": float(closes_arr[-1]) if n > 0 else None,
                "high_60d": float(np.max(highs_arr[-60:])) if n > 0 else None,
                "low_60d": float(np.min(lows_arr[-60:])) if n > 0 else None,
                "ma5": round(ma5, 2) if ma5 else None,
                "ma10": round(ma10, 2) if ma10 else None,
                "ma20": round(ma20, 2) if ma20 else None,
            }
        except Exception as e:
            return {"error": f"美股K线获取失败: {str(e)}"}

    async def _fetch_history_sina(self, sina_symbol: str, days: int = 60) -> dict:
        """通过新浪HTTP API获取历史K线 (可靠)"""
        try:
            url = "https://money.finance.sina.com.cn/quotes_service/api/json_v2.php/CN_MarketData.getKLineData"
            params = {"symbol": sina_symbol, "scale": "60", "ma": "5,10,20,60", "datalen": str(days)}
            async with httpx.AsyncClient(timeout=15) as client:
                resp = await client.get(url, params=params)
                data = resp.json()

            if not data or not isinstance(data, list):
                return {"error": "新浪K线数据为空"}

            import numpy as np
            dates, opens, highs, lows, closes, volumes = [], [], [], [], [], []
            for item in data[-days:]:
                dates.append(item["day"])
                opens.append(float(item["open"]))
                highs.append(float(item["high"]))
                lows.append(float(item["low"]))
                closes.append(float(item["close"]))
                volumes.append(float(item["volume"]))

            closes_arr = np.array(closes, dtype=float)
            highs_arr = np.array(highs, dtype=float)
            lows_arr = np.array(lows, dtype=float)
            volumes_arr = np.array(volumes, dtype=float)
            n = len(closes_arr)

            ma5 = float(np.mean(closes_arr[-5:])) if n>=5 else None
            ma10 = float(np.mean(closes_arr[-10:])) if n>=10 else None
            ma20 = float(np.mean(closes_arr[-20:])) if n>=20 else None
            ma60 = float(np.mean(closes_arr[-60:])) if n>=60 else None

            trend = "数据不足"
            if ma5 and ma10 and ma20:
                if ma5>ma10>ma20: trend="多头排列(上升)"
                elif ma5<ma10<ma20: trend="空头排列(下降)"
                elif ma5>ma20: trend="震荡偏多"
                elif ma5<ma20: trend="震荡偏空"
                else: trend="均线缠绕"

            # MACD
            def ema(d, p):
                if len(d)<p: return None
                a=2/(p+1); r=np.zeros_like(d); r[0]=d[0]
                for i in range(1,len(d)): r[i]=a*d[i]+(1-a)*r[i-1]
                return r
            e12=ema(closes_arr,12); e26=ema(closes_arr,26)
            macd_dif=macd_dea=macd_hist=macd_signal=None
            if e12 is not None and e26 is not None:
                dif=e12-e26; dea_arr=ema(dif,9); macd_h=2*(dif-dea_arr)
                macd_dif=round(float(dif[-1]),3); macd_dea=round(float(dea_arr[-1]),3); macd_hist=round(float(macd_h[-1]),3)
                if n>=2 and dif[-2]<dea_arr[-2] and dif[-1]>dea_arr[-1]: macd_signal="金叉(看涨)"
                elif n>=2 and dif[-2]>dea_arr[-2] and dif[-1]<dea_arr[-1]: macd_signal="死叉(看跌)"
                elif macd_dif>macd_dea: macd_signal="DIF>DEA(偏多)"
                else: macd_signal="DIF<DEA(偏空)"

            rsi14=rsi_signal=None
            if n>=15:
                d=np.diff(closes_arr); g=np.where(d>0,d,0); l=np.where(d<0,-d,0)
                ag=np.mean(g[-14:]); al=np.mean(l[-14:])
                rsi14=round(float(100-100/(1+ag/al)),1) if al>0 else 100.0
                if rsi14>70: rsi_signal=f"RSI={rsi14}，超买"
                elif rsi14<30: rsi_signal=f"RSI={rsi14}，超卖"
                else: rsi_signal=f"RSI={rsi14}，正常"

            boll_sig=None; bu=bm=bl=None
            if n>=20 and ma20:
                s=float(np.std(closes_arr[-20:])); bu=round(ma20+2*s,2); bm=round(ma20,2); bl=round(ma20-2*s,2)
                bw=round((bu-bl)/bm*100,1); lc=closes_arr[-1]
                if lc>bu: boll_sig=f"突破上轨{bu}，超买"
                elif lc<bl: boll_sig=f"跌破下轨{bl}，超卖"
                else: boll_sig=f"中轨{'上方' if lc>bm else '下方'}，带宽{bw}%"

            vol_sig=None; v5=v20=vr=None
            if n>=20:
                v5=float(np.mean(volumes_arr[-5:])); v20=float(np.mean(volumes_arr[-20:]))
                vr=round(v5/v20,2) if v20 else 1.0
                if vr>1.5: vol_sig=f"放量({vr}倍)"
                elif vr<0.5: vol_sig=f"缩量({vr}倍)"
                else: vol_sig=f"正常({vr}倍)"

            chg5=round(float((closes_arr[-1]/closes_arr[-5]-1)*100),2) if n>=6 else None
            chg20=round(float((closes_arr[-1]/closes_arr[-20]-1)*100),2) if n>=21 else None

            return {
                "dates": dates, "opens": opens, "highs": highs, "lows": lows,
                "closes": closes, "volumes": volumes,
                "latest_close": float(closes_arr[-1]),
                "high_60d": float(np.max(highs_arr[-60:])),
                "low_60d": float(np.min(lows_arr[-60:])),
                "chg_5d_pct": chg5, "chg_20d_pct": chg20,
                "ma5": round(ma5,2) if ma5 else None,
                "ma10": round(ma10,2) if ma10 else None,
                "ma20": round(ma20,2) if ma20 else None,
                "ma60": round(ma60,2) if ma60 else None,
                "trend": trend,
                "macd_dif": macd_dif, "macd_dea": macd_dea, "macd_hist": macd_hist, "macd_signal": macd_signal,
                "rsi14": rsi14, "rsi_signal": rsi_signal,
                "boll_upper": bu, "boll_mid": bm, "boll_lower": bl, "boll_signal": boll_sig,
                "vol_ma5": float(v5) if v5 else None, "vol_ma20": float(v20) if v20 else None,
                "vol_ratio": vr, "vol_signal": vol_sig,
                "support_1": round(float(closes_arr[-1])*0.95,2),
                "support_2": round(float(closes_arr[-1])*0.90,2),
                "resistance_1": round(float(closes_arr[-1])*1.05,2),
                "resistance_2": round(float(closes_arr[-1])*1.10,2),
            }
        except Exception as e:
            return {"error": f"新浪K线获取失败: {str(e)}"}

    async def _fetch_history_eastmoney(self, symbol: str, days: int = 60) -> dict:
        """通过东方财富HTTP API直接获取K线 (绕过akshare，秒级响应)"""
        try:
            code = symbol.zfill(6)
            # 判断市场: 6开头=上海, 其他=深圳
            secid = f"1.{code}" if code.startswith("6") else f"0.{code}"
            url = "https://push2his.eastmoney.com/api/qt/stock/kline/get"
            params = {
                "secid": secid,
                "fields1": "f1,f2,f3,f4,f5,f6",
                "fields2": "f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61",
                "klt": "101",  # 日K
                "fqt": "1",    # 前复权
                "end": "20500101",
                "lmt": str(days + 10),
            }
            async with httpx.AsyncClient(timeout=15) as client:
                resp = await client.get(url, params=params)
                data = resp.json()

            if not data.get("data") or not data["data"].get("klines"):
                return {"error": "东方财富K线数据为空"}

            klines = data["data"]["klines"]
            import numpy as np

            dates, opens, highs, lows, closes, volumes = [], [], [], [], [], []
            for line in klines[-days:]:
                parts = line.split(",")
                dates.append(parts[0])
                opens.append(float(parts[1]))
                closes.append(float(parts[2]))
                highs.append(float(parts[3]))
                lows.append(float(parts[4]))
                volumes.append(float(parts[5]))

            closes_arr = np.array(closes, dtype=float)
            highs_arr = np.array(highs, dtype=float)
            lows_arr = np.array(lows, dtype=float)
            volumes_arr = np.array(volumes, dtype=float)
            n = len(closes_arr)

            # 计算技术指标
            def ema(data, period):
                if len(data) < period: return None
                alpha = 2/(period+1)
                r = np.zeros_like(data); r[0]=data[0]
                for i in range(1,len(data)): r[i]=alpha*data[i]+(1-alpha)*r[i-1]
                return r

            ma5 = float(np.mean(closes_arr[-5:])) if n>=5 else None
            ma10 = float(np.mean(closes_arr[-10:])) if n>=10 else None
            ma20 = float(np.mean(closes_arr[-20:])) if n>=20 else None
            ma60 = float(np.mean(closes_arr[-60:])) if n>=60 else None

            trend = "数据不足"
            if ma5 and ma10 and ma20:
                if ma5>ma10>ma20: trend="多头排列(上升趋势)"
                elif ma5<ma10<ma20: trend="空头排列(下降趋势)"
                elif ma5>ma20: trend="震荡偏多"
                elif ma5<ma20: trend="震荡偏空"
                else: trend="均线缠绕"

            # MACD
            e12=ema(closes_arr,12); e26=ema(closes_arr,26)
            macd_dif=macd_dea=macd_hist=macd_signal=None
            if e12 is not None and e26 is not None:
                dif=e12-e26; dea_arr=ema(dif,9); macd_h=2*(dif-dea_arr)
                macd_dif=round(float(dif[-1]),3); macd_dea=round(float(dea_arr[-1]),3); macd_hist=round(float(macd_h[-1]),3)
                if n>=2 and dif[-2]<dea_arr[-2] and dif[-1]>dea_arr[-1]: macd_signal="金叉(看涨)"
                elif n>=2 and dif[-2]>dea_arr[-2] and dif[-1]<dea_arr[-1]: macd_signal="死叉(看跌)"
                elif macd_dif>macd_dea: macd_signal="DIF>DEA(偏多)"
                else: macd_signal="DIF<DEA(偏空)"

            # RSI(14)
            rsi14=rsi_signal=None
            if n>=15:
                d=np.diff(closes_arr); g=np.where(d>0,d,0); l=np.where(d<0,-d,0)
                ag=np.mean(g[-14:]); al=np.mean(l[-14:])
                rsi14=round(float(100-100/(1+ag/al)),1) if al>0 else 100.0
                if rsi14>70: rsi_signal=f"RSI={rsi14}，超买"
                elif rsi14<30: rsi_signal=f"RSI={rsi14}，超卖"
                else: rsi_signal=f"RSI={rsi14}，正常"

            # 布林带
            boll_sig=None
            if n>=20 and ma20 is not None:
                s=float(np.std(closes_arr[-20:])); bu=round(ma20+2*s,2); bm=round(ma20,2); bl=round(ma20-2*s,2)
                bw=round((bu-bl)/bm*100,1)
                lc=closes_arr[-1]
                if lc>bu: boll_sig=f"突破上轨{bu}，超买"
                elif lc<bl: boll_sig=f"跌破下轨{bl}，超卖"
                else: boll_sig=f"中轨{'上方' if lc>bm else '下方'}，带宽{bw}%"
            else: bu=bm=bl=None

            # 量价
            vol_sig=None
            if n>=20:
                v5=float(np.mean(volumes_arr[-5:])); v20=float(np.mean(volumes_arr[-20:]))
                vr=round(v5/v20,2) if v20>0 else 1.0
                if vr>1.5: vol_sig=f"放量({vr}倍)"
                elif vr<0.5: vol_sig=f"缩量({vr}倍)"
                else: vol_sig=f"正常({vr}倍)"
            else: v5=v20=vr=None

            chg5=round(float((closes_arr[-1]/closes_arr[-5]-1)*100),2) if n>=6 else None
            chg20=round(float((closes_arr[-1]/closes_arr[-20]-1)*100),2) if n>=21 else None

            return {
                "dates": dates, "opens": opens, "highs": highs, "lows": lows,
                "closes": closes, "volumes": volumes,
                "latest_close": float(closes_arr[-1]),
                "high_60d": float(np.max(highs_arr[-min(60,n):])),
                "low_60d": float(np.min(lows_arr[-min(60,n):])),
                "chg_5d_pct": chg5, "chg_20d_pct": chg20,
                "ma5": round(ma5,2) if ma5 else None,
                "ma10": round(ma10,2) if ma10 else None,
                "ma20": round(ma20,2) if ma20 else None,
                "ma60": round(ma60,2) if ma60 else None,
                "trend": trend,
                "macd_dif": macd_dif, "macd_dea": macd_dea, "macd_hist": macd_hist, "macd_signal": macd_signal,
                "rsi14": rsi14, "rsi_signal": rsi_signal,
                "boll_upper": bu, "boll_mid": bm, "boll_lower": bl, "boll_signal": boll_sig,
                "vol_ma5": float(v5) if v5 else None, "vol_ma20": float(v20) if v20 else None,
                "vol_ratio": vr, "vol_signal": vol_sig,
                "support_1": round(float(closes_arr[-1])*0.95,2),
                "support_2": round(float(closes_arr[-1])*0.90,2),
                "resistance_1": round(float(closes_arr[-1])*1.05,2),
                "resistance_2": round(float(closes_arr[-1])*1.10,2),
            }
        except Exception as e:
            return {"error": f"东方财富K线获取失败: {str(e)}"}

    def _sync_fetch_history(self, symbol: str, days: int = 60) -> dict:
        """同步获取历史K线 + 计算所有技术指标"""
        try:
            import akshare as ak
            import numpy as np

            code = symbol.zfill(6)
            # 尝试多个K线数据源
            from datetime import datetime, timedelta
            end_d = datetime.now().strftime("%Y%m%d")
            start_d = (datetime.now() - timedelta(days=days + 30)).strftime("%Y%m%d")

            df = None
            hist_sources = [
                # stock_zh_a_hist_tx: start_date/end_date
                ("stock_zh_a_hist_tx", {"symbol": code, "start_date": start_d, "end_date": end_d, "adjust": "qfq"}),
                # stock_zh_a_hist: period
                ("stock_zh_a_hist", {"symbol": code, "period": "daily", "adjust": "qfq"}),
            ]
            for func_name, kwargs in hist_sources:
                func = getattr(ak, func_name, None)
                if func is None:
                    continue
                try:
                    df = self._retry_akshare(func, **kwargs)
                    if df is not None and len(df) > 0:
                        break
                except Exception:
                    continue

            if df is None or len(df) == 0:
                return {"error": "无历史数据"}

            recent = df.tail(max(days, 60))  # 至少60天用于指标计算
            closes = np.array(recent["收盘"].values, dtype=float)
            highs = np.array(recent["最高"].values, dtype=float)
            lows = np.array(recent["最低"].values, dtype=float)
            volumes = np.array(recent["成交量"].values, dtype=float)

            n = len(closes)

            # ── 均线 ──────────────────────
            def ema(data, period):
                """指数移动平均"""
                if len(data) < period:
                    return None
                alpha = 2 / (period + 1)
                result = np.zeros_like(data)
                result[0] = data[0]
                for i in range(1, len(data)):
                    result[i] = alpha * data[i] + (1 - alpha) * result[i - 1]
                return result

            def sma(data, period):
                """简单移动平均"""
                if len(data) < period:
                    return np.full_like(data, np.nan)
                result = np.full_like(data, np.nan)
                for i in range(period - 1, len(data)):
                    result[i] = np.mean(data[i - period + 1 : i + 1])
                return result

            ma5 = float(np.mean(closes[-5:])) if n >= 5 else None
            ma10 = float(np.mean(closes[-10:])) if n >= 10 else None
            ma20 = float(np.mean(closes[-20:])) if n >= 20 else None
            ma60 = float(np.mean(closes[-60:])) if n >= 60 else None
            ma5_arr = sma(closes, 5)
            ma10_arr = sma(closes, 10)
            ma20_arr = sma(closes, 20)

            # ── MACD (12, 26, 9) ──────
            ema12 = ema(closes, 12)
            ema26 = ema(closes, 26)
            if ema12 is not None and ema26 is not None:
                dif = ema12 - ema26
                dea_arr = ema(dif, 9)
                macd_hist = 2 * (dif - dea_arr)  # MACD柱
                dif_latest = float(dif[-1])
                dea_latest = float(dea_arr[-1])
                macd_hist_latest = float(macd_hist[-1])
                # 金叉/死叉
                if n >= 2 and dif[-2] < dea_arr[-2] and dif[-1] > dea_arr[-1]:
                    macd_signal = "金叉(看涨)"
                elif n >= 2 and dif[-2] > dea_arr[-2] and dif[-1] < dea_arr[-1]:
                    macd_signal = "死叉(看跌)"
                elif dif_latest > dea_latest:
                    macd_signal = "DIF在DEA上方(偏多)"
                else:
                    macd_signal = "DIF在DEA下方(偏空)"
            else:
                dif_latest = dea_latest = macd_hist_latest = None
                macd_signal = "数据不足"

            # ── RSI (14) ──────────────
            if n >= 15:
                deltas = np.diff(closes)
                gains = np.where(deltas > 0, deltas, 0)
                losses = np.where(deltas < 0, -deltas, 0)
                avg_gain = np.mean(gains[-14:])
                avg_loss = np.mean(losses[-14:])
                if avg_loss == 0:
                    rsi14 = 100.0
                else:
                    rs = avg_gain / avg_loss
                    rsi14 = float(100 - 100 / (1 + rs))
                if rsi14 > 70:
                    rsi_signal = f"RSI={rsi14:.1f}，超买区域"
                elif rsi14 < 30:
                    rsi_signal = f"RSI={rsi14:.1f}，超卖区域"
                else:
                    rsi_signal = f"RSI={rsi14:.1f}，正常区间"
            else:
                rsi14 = None
                rsi_signal = "数据不足"

            # ── 布林带 (20, 2) ──────
            if n >= 20 and ma20_arr is not None:
                std20 = float(np.std(closes[-20:]))
                boll_upper = float(ma20 + 2 * std20)
                boll_mid = float(ma20)
                boll_lower = float(ma20 - 2 * std20)
                boll_width = float((boll_upper - boll_lower) / boll_mid * 100)  # 带宽百分比
                latest_c = closes[-1]
                if latest_c > boll_upper:
                    boll_signal = f"价格突破上轨({boll_upper:.2f})，超买"
                elif latest_c < boll_lower:
                    boll_signal = f"价格跌破下轨({boll_lower:.2f})，超卖"
                else:
                    # 在中轨上方还是下方
                    pos = "上方" if latest_c > boll_mid else "下方"
                    boll_signal = f"价格在中轨{pos}，带宽{boll_width:.1f}%"
            else:
                boll_upper = boll_mid = boll_lower = boll_width = None
                boll_signal = "数据不足"

            # ── 量价分析 ──────────────
            if n >= 20:
                vol_ma5 = float(np.mean(volumes[-5:]))
                vol_ma20 = float(np.mean(volumes[-20:]))
                vol_ratio = float(vol_ma5 / vol_ma20) if vol_ma20 > 0 else 1.0
                if vol_ratio > 1.5:
                    vol_signal = f"放量({vol_ratio:.1f}倍)，5日均量显著高于20日"
                elif vol_ratio < 0.5:
                    vol_signal = f"缩量({vol_ratio:.1f}倍)，5日均量显著低于20日"
                else:
                    vol_signal = f"正常({vol_ratio:.1f}倍)"
            else:
                vol_ma5 = vol_ma20 = vol_ratio = None
                vol_signal = "数据不足"

            # ── 趋势判断 ──────────────
            if ma5 and ma10 and ma20:
                if ma5 > ma10 > ma20:
                    trend = "多头排列 (短期>中期>长期，上升趋势)"
                elif ma5 < ma10 < ma20:
                    trend = "空头排列 (短期<中期<长期，下降趋势)"
                elif ma5 > ma20 and ma10 < ma20:
                    trend = "震荡偏多 (短均上穿长均)"
                elif ma5 < ma20 and ma10 > ma20:
                    trend = "震荡偏空 (短均下穿长均)"
                else:
                    trend = "均线缠绕，方向不明"
            else:
                trend = "数据不足"

            # ── 支撑/阻力位 ──────────
            high_60d = float(np.max(highs[-min(60, n):]))
            low_60d = float(np.min(lows[-min(60, n):]))
            latest_close = float(closes[-1])
            # 简单斐波那契
            range_60d = high_60d - low_60d
            support_1 = round(latest_close * 0.95, 2)  # 5% 回调
            support_2 = round(latest_close * 0.90, 2)  # 10% 回调
            resistance_1 = round(latest_close * 1.05, 2)
            resistance_2 = round(latest_close * 1.10, 2)

            # ── 价格动量 ──────────────
            chg_5d = float((closes[-1] / closes[-5] - 1) * 100) if n >= 6 else None
            chg_20d = float((closes[-1] / closes[-20] - 1) * 100) if n >= 21 else None

            return {
                # 原始数据
                "dates": recent["日期"].tolist()[-days:],
                "opens": recent["开盘"].tolist()[-days:],
                "highs": recent["最高"].tolist()[-days:],
                "lows": recent["最低"].tolist()[-days:],
                "closes": recent["收盘"].tolist()[-days:],
                "volumes": recent["成交量"].tolist()[-days:],

                # 价格摘要
                "latest_close": latest_close,
                "high_60d": high_60d,
                "low_60d": low_60d,
                "chg_5d_pct": round(chg_5d, 2) if chg_5d else None,
                "chg_20d_pct": round(chg_20d, 2) if chg_20d else None,

                # 均线
                "ma5": round(ma5, 2) if ma5 else None,
                "ma10": round(ma10, 2) if ma10 else None,
                "ma20": round(ma20, 2) if ma20 else None,
                "ma60": round(ma60, 2) if ma60 else None,
                "trend": trend,

                # MACD
                "macd_dif": round(dif_latest, 3) if dif_latest else None,
                "macd_dea": round(dea_latest, 3) if dea_latest else None,
                "macd_hist": round(macd_hist_latest, 3) if macd_hist_latest else None,
                "macd_signal": macd_signal,

                # RSI
                "rsi14": round(rsi14, 1) if rsi14 else None,
                "rsi_signal": rsi_signal,

                # 布林带
                "boll_upper": round(boll_upper, 2) if boll_upper else None,
                "boll_mid": round(boll_mid, 2) if boll_mid else None,
                "boll_lower": round(boll_lower, 2) if boll_lower else None,
                "boll_signal": boll_signal,

                # 量价
                "vol_ma5": float(vol_ma5) if vol_ma5 else None,
                "vol_ma20": float(vol_ma20) if vol_ma20 else None,
                "vol_ratio": round(vol_ratio, 2) if vol_ratio else None,
                "vol_signal": vol_signal,

                # 支撑/阻力
                "support_1": support_1,
                "support_2": support_2,
                "resistance_1": resistance_1,
                "resistance_2": resistance_2,
            }
        except Exception as e:
            return {"error": f"历史行情获取失败: {str(e)}"}

    async def fetch_financial_statements(self, symbol: str) -> dict:
        """获取最新财务报告摘要 — 营收/利润/现金流"""
        return await asyncio.to_thread(self._sync_fetch_statements, symbol)

    def _sync_fetch_statements(self, symbol: str) -> dict:
        """同步获取财务报表"""
        try:
            import akshare as ak

            code = symbol.zfill(6)

            # 获取财务摘要
            finance = self._retry_akshare(ak.stock_financial_abstract, symbol=code)

            if finance is None or len(finance) == 0:
                return {"error": "无财务数据"}

            # 取最近4个季度
            recent = finance.head(4)

            result = {
                "quarters": [],
                "metrics": {},
            }

            for _, row in recent.iterrows():
                quarter_data = {}
                for col in finance.columns:
                    if col != "日期" and col != "周期":
                        quarter_data[col] = str(row[col]) if row[col] is not None else ""
                if "日期" in finance.columns:
                    quarter_data["date"] = str(row["日期"])
                result["quarters"].append(quarter_data)

            # 提取关键指标
            if len(recent) > 0:
                first = recent.iloc[0]
                for col in ["营业总收入", "净利润", "经营活动产生的现金流量净额",
                           "归属于母公司股东的净利润", "基本每股收益"]:
                    if col in first.index:
                        result["metrics"][col] = str(first[col])

            return result
        except Exception as e:
            return {"error": f"财务报表获取失败: {str(e)}"}

    async def fetch_sina_us_realtime(self, symbol: str) -> dict:
        """获取新浪美股实时行情 — urllib直连，不依赖httpx"""
        import urllib.request
        url = f"https://hq.sinajs.cn/list=gb_{symbol.lower()}"
        try:
            # 用线程池跑同步urllib，避免httpx的兼容问题
            loop = asyncio.get_event_loop()
            def _fetch():
                req = urllib.request.Request(url, headers={"Referer": "https://finance.sina.com.cn"})
                with urllib.request.urlopen(req, timeout=10) as resp:
                    return resp.read().decode("gbk")
            text = await loop.run_in_executor(None, _fetch)

            data_str = text.split('"')[1]
            parts = data_str.split(",")
            if len(parts) < 20:
                return {"error": f"美股数据格式异常: {data_str[:100]}"}

            return {
                "name": parts[0],
                "price": float(parts[1]),
                "change_pct": float(parts[2]),
                "date": parts[3],
                "change": float(parts[4]) if parts[4] else 0,
                "open": float(parts[5]) if parts[5] else None,
                "high": float(parts[6]) if parts[6] else None,
                "low": float(parts[7]) if parts[7] else None,
                "52w_high": float(parts[8]) if parts[8] else None,
                "52w_low": float(parts[9]) if parts[9] else None,
                "volume": int(float(parts[10])) if parts[10] else 0,
                "avg_volume": int(float(parts[11])) if parts[11] else 0,
                "market_cap": parts[12] if parts[12] else "",
                # PE/EPS from Sina US are not standard metrics, skip
                "prev_close": float(parts[26]) if len(parts) > 26 and parts[26] else None,
            }
        except Exception as e:
            return {"error": f"新浪美股获取失败: {str(e)}"}

    def _generate_cache_key(self, url: str) -> str:
        return hashlib.md5(url.encode()).hexdigest()


# 全局单例
fetcher = DataFetcher()
