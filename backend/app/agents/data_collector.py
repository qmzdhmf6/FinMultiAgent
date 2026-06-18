"""数据采集 Agent — 在分析前自动收集全方位数据 (实时行情 + 财务指标 + 历史K线 + 新闻)"""

import asyncio

from app.data.fetcher import fetcher
from app.data.cleaner import cleaner
from app.rag.document_loader import DocumentLoader
from app.rag.chunker import TextChunker
from app.rag.embedder import embedder
from app.rag.vector_store import vector_store


class DataCollectorAgent:
    """数据采集智能体 — 协调多源数据获取、清洗和索引"""

    def __init__(self):
        self.fetcher = fetcher
        self.cleaner = cleaner
        self.chunker = TextChunker()

    async def collect_stock_data(self, symbol: str, market: str = "a") -> dict:
        """为一只股票采集全方位数据

        Args:
            symbol: 股票代码 (如 600000 或 AAPL)
            market: 市场 ("a" = A股, "us" = 美股)

        Returns:
            dict 包含行情、新闻、财务数据等
        """
        data_package = {
            "symbol": symbol,
            "market": market,
            "collected_at": "",
            "realtime": {},
            "financial": {},       # akshare 财务指标
            "history": {},          # akshare 历史K线
            "statements": {},       # akshare 财务报表
            "news": [],
            "error_log": [],
        }

        from datetime import datetime
        data_package["collected_at"] = datetime.now().isoformat()

        if market == "a":
            await self._collect_a_stock(symbol, data_package)
        elif market == "us":
            await self._collect_us_stock(symbol, data_package)

        return data_package

    async def _collect_a_stock(self, symbol: str, data_package: dict):
        """采集A股数据 — 并发获取多源数据"""
        code = symbol.zfill(6)
        if code.startswith(("6", "9")):
            sina_symbol = f"sh{code}"
        else:
            sina_symbol = f"sz{code}"

        # 并发获取所有数据源
        results = await asyncio.gather(
            self._safe_fetch_realtime(sina_symbol),
            self._safe_fetch_news(code),
            self._safe_fetch_financial(symbol),
            self._safe_fetch_history(symbol),
            self._safe_fetch_statements(symbol),
            return_exceptions=True,
        )

        # 解包结果
        realtime, news, financial, history, statements = results

        if isinstance(realtime, dict):      data_package["realtime"] = realtime
        else:                                data_package["error_log"].append(f"行情: {realtime}")
        if isinstance(news, list):           data_package["news"] = news
        else:                                data_package["error_log"].append(f"新闻: {news}")
        if isinstance(financial, dict):      data_package["financial"] = financial
        else:                                data_package["error_log"].append(f"财务指标: {financial}")
        if isinstance(history, dict):        data_package["history"] = history
        else:                                data_package["error_log"].append(f"历史K线: {history}")
        if isinstance(statements, dict):     data_package["statements"] = statements
        else:                                data_package["error_log"].append(f"财务报表: {statements}")

    async def _safe_fetch_realtime(self, sina_symbol: str) -> dict:
        try:
            return await self.fetcher.fetch_sina_realtime(sina_symbol)
        except Exception as e:
            return {"error": str(e)}

    async def _safe_fetch_news(self, code: str) -> list:
        try:
            news = await self.fetcher.search_eastmoney_news(code, limit=8)
            for n in news:
                if "title" in n:
                    try:
                        sentiment = await cleaner.analyze_news_sentiment(
                            n.get("title", "") + n.get("summary", "")
                        )
                        n["sentiment"] = sentiment
                    except Exception:
                        n["sentiment"] = {"sentiment": "neutral", "confidence": 0.5}
            return news
        except Exception as e:
            return [{"error": str(e)}]

    async def _safe_fetch_financial(self, symbol: str) -> dict:
        try:
            return await self.fetcher.fetch_financial_indicators(symbol)
        except Exception as e:
            return {"error": str(e)}

    async def _safe_fetch_history(self, symbol: str, market: str = "a") -> dict:
        try:
            return await self.fetcher.fetch_historical_prices(symbol, days=60, market=market)
        except Exception as e:
            return {"error": str(e)}

    async def _safe_fetch_statements(self, symbol: str) -> dict:
        try:
            return await self.fetcher.fetch_financial_statements(symbol)
        except Exception as e:
            return {"error": str(e)}

    async def _collect_us_stock(self, symbol: str, data_package: dict):
        """采集美股数据 — 优先新浪(直连)，备选Yahoo(需代理)"""
        # 1. 新浪美股实时行情 (国内直连)
        try:
            sina = await self.fetcher.fetch_sina_us_realtime(symbol)
            if "error" not in sina:
                data_package["realtime"] = {
                    "name": sina.get("name", symbol),
                    "price": sina.get("price"),
                    "prev_close": sina.get("prev_close"),
                    "open": sina.get("open"),
                    "high": sina.get("high"),
                    "low": sina.get("low"),
                    "volume": sina.get("volume"),
                    "change_pct": sina.get("change_pct"),
                }
                data_package["financial"] = {
                    "company_name": sina.get("name", symbol),
                    "total_market_value": sina.get("market_cap", ""),
                    "52w_high": sina.get("52w_high"),
                    "52w_low": sina.get("52w_low"),
                }
            else:
                data_package["error_log"].append(f"Sina US: {sina['error']}")
        except Exception as e:
            data_package["error_log"].append(f"Sina US: {e}")

        # 2. Yahoo Finance (备选，需代理，数据更全)
        try:
            yahoo = await self.fetcher.fetch_yahoo_finance(symbol)
            if "error" not in yahoo:
                # 补充新浪没有的数据
                if not data_package["financial"].get("pb"):
                    data_package["financial"]["pb"] = yahoo.get("pb", "")
                    data_package["financial"]["pe_forward"] = yahoo.get("pe_forward", "")
                    data_package["financial"]["industry"] = yahoo.get("sector", "")
                # Yahoo K线
                hist = yahoo.get("history", [])
                if hist:
                    data_package["history"] = {
                        "dates": [h["date"] for h in hist],
                        "opens": [h["open"] for h in hist],
                        "highs": [h["high"] for h in hist],
                        "lows": [h["low"] for h in hist],
                        "closes": [h["close"] for h in hist],
                        "volumes": [h["volume"] for h in hist],
                        "latest_close": hist[-1]["close"] if hist else None,
                    }
        except Exception as e:
            data_package["error_log"].append(f"Yahoo: {e}")

        # 3. 美股K线 — 优先Yahoo(已在上面), 备选akshare
        if not data_package.get("history"):
            try:
                us_hist = await self._safe_fetch_history(symbol, market="us")
                if "error" not in us_hist:
                    data_package["history"] = us_hist
            except Exception as e:
                data_package["error_log"].append(f"US K-line: {e}")

    def build_analysis_context(self, data_package: dict) -> str:
        """将采集到的数据打包为结构化的分析上下文文本

        关键原则：有任何数据就展示，不因为单个字段缺失而跳过整个区块
        """
        parts = []
        symbol = data_package.get("symbol", "")

        financial = data_package.get("financial", {})
        quote = data_package.get("realtime", {})
        history = data_package.get("history", {})
        statements = data_package.get("statements", {})
        news = data_package.get("news", [])

        # ─── 1. 公司概况 ──────────────────
        # 从 financial (akshare) 或 realtime (Sina) 或 statements 中取公司名
        company = (
            financial.get("company_name", "")
            or quote.get("name", "")
            or symbol
        )
        industry = financial.get("industry", "")
        total_mv = financial.get("total_market_value", "")
        circ_mv = financial.get("circulating_market_value", "")

        overview_lines = [f"- 股票代码: {symbol}", f"- 公司名称: {company}"]
        if industry:
            overview_lines.append(f"- 所属行业: {industry}")
        if total_mv:
            overview_lines.append(f"- 总市值: {total_mv}")
        if circ_mv:
            overview_lines.append(f"- 流通市值: {circ_mv}")
        parts.append("## 公司概况\n" + "\n".join(overview_lines))

        # ─── 2. 实时行情 ──────────────────
        has_quote = quote and not quote.get("error")
        if has_quote:
            q_lines = []
            if quote.get("price"):
                q_lines.append(f"- 最新价: {quote['price']} 元")
            if quote.get("change_pct") not in (None, ""):
                q_lines.append(f"- 涨跌幅: {quote['change_pct']}%")
            if quote.get("high") not in (None, ""):
                q_lines.append(f"- 今日最高: {quote['high']}")
            if quote.get("low") not in (None, ""):
                q_lines.append(f"- 今日最低: {quote['low']}")
            if quote.get("open") not in (None, ""):
                q_lines.append(f"- 今日开盘: {quote['open']}")
            if quote.get("prev_close") not in (None, ""):
                q_lines.append(f"- 昨收: {quote['prev_close']}")
            if quote.get("volume") not in (None, ""):
                q_lines.append(f"- 成交量: {quote['volume']} 手")
            if quote.get("amount") not in (None, ""):
                q_lines.append(f"- 成交额: {quote['amount']} 元")
            if q_lines:
                parts.append("## 实时行情\n" + "\n".join(q_lines))

        # ─── 3. 估值指标 ──────────────────
        fin_ok = financial and not financial.get("error")
        if fin_ok:
            val_lines = []
            pe = financial.get("pe_dynamic", "")
            pb = financial.get("pb", "")
            pe_ttm = financial.get("pe_ttm", "")
            pe_pct = financial.get("pe_percentile", "")
            if pe:
                val_lines.append(f"- 动态PE: {pe}")
            if pe_ttm:
                val_lines.append(f"- PE(TTM): {pe_ttm}")
            if pb:
                val_lines.append(f"- 市净率PB: {pb}")
            if pe_pct:
                val_lines.append(f"- PE历史分位数(5年): {pe_pct}%")
            if financial.get("pe_current"):
                val_lines.append(f"- 当前PE: {financial['pe_current']}")
            if financial.get("pe_min_5y") not in (None, ""):
                val_lines.append(f"- 5年PE最低: {financial['pe_min_5y']}")
            if financial.get("pe_max_5y") not in (None, ""):
                val_lines.append(f"- 5年PE最高: {financial['pe_max_5y']}")
            if val_lines:
                parts.append("## 核心估值指标\n" + "\n".join(val_lines))

        # 如果 akshare 失败但有 Sina 行情，从行情推估值
        if not fin_ok and has_quote and quote.get("price") and quote.get("prev_close"):
            parts.append("## 估值参考 (仅行情数据)\n"
                        f"- 当前价格: {quote['price']} 元\n"
                        f"- 今日涨跌: {quote.get('change_pct', '?')}%\n"
                        f"- (请基于行业知识估算PE/PB)")

        # ─── 4. 财务数据 ──────────────────
        stmt_ok = statements and not statements.get("error")
        metrics = statements.get("metrics", {}) if stmt_ok else {}
        quarters = statements.get("quarters", []) if stmt_ok else []

        if metrics:
            parts.append("## 最新财务数据\n" + "\n".join(
                f"- {k}: {v}" for k, v in metrics.items() if v
            ))
        if quarters:
            q_lines = []
            for q in quarters[:4]:
                date = q.get("date", "?")
                revenue = q.get("营业总收入") or q.get("营业总收入(万元)") or "-"
                profit = q.get("净利润") or q.get("净利润(万元)") or "-"
                q_lines.append(f"- {date}: 营收 {revenue} | 净利润 {profit}")
            parts.append("\n### 近4季度\n" + "\n".join(q_lines))

        # ─── 5. 技术面数据 ──────────────────
        hist_ok = history and not history.get("error")
        if hist_ok and history.get("latest_close"):
            t_lines = [
                "### 价格数据",
                f"- 最新收盘: {history.get('latest_close', '?')}",
                f"- 60日最高: {history.get('high_60d', '?')}",
                f"- 60日最低: {history.get('low_60d', '?')}",
            ]
            if history.get("chg_5d_pct") is not None:
                t_lines.append(f"- 近5日涨跌: {history['chg_5d_pct']}%")
            if history.get("chg_20d_pct") is not None:
                t_lines.append(f"- 近20日涨跌: {history['chg_20d_pct']}%")

            # 均线
            t_lines.append("\n### 均线系统")
            t_lines.append(f"- MA5: {history.get('ma5', '?')}  MA10: {history.get('ma10', '?')}  MA20: {history.get('ma20', '?')}  MA60: {history.get('ma60', '?')}")
            t_lines.append(f"- 均线形态: {history.get('trend', '?')}")

            # MACD
            t_lines.append("\n### MACD (12,26,9)")
            t_lines.append(f"- DIF: {history.get('macd_dif', '?')}  DEA: {history.get('macd_dea', '?')}  MACD柱: {history.get('macd_hist', '?')}")
            t_lines.append(f"- 信号: {history.get('macd_signal', '?')}")

            # RSI
            t_lines.append("\n### RSI (14)")
            t_lines.append(f"- RSI值: {history.get('rsi14', '?')}")
            t_lines.append(f"- 信号: {history.get('rsi_signal', '?')}")

            # 布林带
            t_lines.append("\n### 布林带 (20,2)")
            t_lines.append(f"- 上轨: {history.get('boll_upper', '?')}  中轨: {history.get('boll_mid', '?')}  下轨: {history.get('boll_lower', '?')}")
            t_lines.append(f"- 信号: {history.get('boll_signal', '?')}")

            # 量价
            t_lines.append("\n### 量价分析")
            t_lines.append(f"- 5日均量: {history.get('vol_ma5', '?')}  20日均量: {history.get('vol_ma20', '?')}  量比: {history.get('vol_ratio', '?')}")
            t_lines.append(f"- 信号: {history.get('vol_signal', '?')}")

            # 支撑/阻力
            t_lines.append("\n### 关键价位")
            t_lines.append(f"- 支撑1(5%回调): {history.get('support_1', '?')}  支撑2(10%回调): {history.get('support_2', '?')}")
            t_lines.append(f"- 阻力1(5%涨幅): {history.get('resistance_1', '?')}  阻力2(10%涨幅): {history.get('resistance_2', '?')}")

            # 最近5天收盘价
            dates = history.get("dates", [])
            closes = history.get("closes", [])
            if dates and closes and len(dates) >= 5:
                t_lines.append("\n### 近5日收盘价")
                for i in range(-min(5, len(dates)), 0):
                    t_lines.append(f"- {dates[i]}: {closes[i]}")

            parts.append("## 技术面数据\n" + "\n".join(t_lines))
        elif hist_ok and history.get("dates"):
            dates = history["dates"]
            closes = history.get("closes", [])
            t_lines = [f"- 获取到 {len(dates)} 个交易日原始数据"]
            if closes:
                t_lines.append(f"- 最新收盘: {closes[-1]}")
                if len(closes) >= 5:
                    t_lines.append(f"- 5日均价(简易): {sum(closes[-5:])/5:.2f}")
            parts.append("## 技术面数据\n" + "\n".join(t_lines))

        # ─── 6. 近期新闻 ──────────────────
        real_news = [n for n in news if "title" in n and "error" not in n]
        if real_news:
            n_lines = [f"共 {len(real_news)} 条"]
            for n in real_news[:6]:
                s = n.get("sentiment", {}).get("sentiment", "neutral")
                icon = {"positive": "+", "negative": "-", "neutral": "o"}.get(s, "o")
                n_lines.append(f"- [{icon}] {n['title']} ({n.get('date', '')})")
            parts.append("\n## 近期新闻\n" + "\n".join(n_lines))

        # ─── 7. 错误日志(精简) ──────────────────
        errors = data_package.get("error_log", [])
        if errors:
            parts.append("\n## 数据采集备注\n" + "\n".join(f"- {e}" for e in errors[:3]))

        # ─── 合并并截断 ──────────────────
        context = "\n\n".join(parts)

        # 智能截断：保留核心，削新闻和技术面细节
        max_len = 8000
        if len(context) > max_len:
            # 简单截断+标注
            context = context[:max_len] + "\n\n...(数据已截断，保留核心指标)"

        return context

    async def index_to_knowledge_base(self, text: str, source: str):
        """将采集到的数据索引到向量知识库"""
        chunks = self.chunker.chunk_text(text, source=source)
        texts = [c.content for c in chunks]
        embeddings = await embedder.embed_texts(texts)
        metadatas = [c.metadata for c in chunks]
        vector_store.add_documents(texts, embeddings, metadatas)


# 全局单例
data_collector = DataCollectorAgent()
