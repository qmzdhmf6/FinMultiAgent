"""REST API — 研报相关路由"""

import json
import uuid
from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from app.orchestration.debate_flow import orchestrator

router = APIRouter(prefix="/api/v1/research", tags=["research"])

# ─── 内存任务存储 (后续可换 PostgreSQL) ───
_task_store: dict[str, dict] = {}


class ResearchRequest(BaseModel):
    stock_symbol: str = Field(..., description="股票代码", examples=["600000", "AAPL"])
    stock_name: str = Field(default="", description="股票名称")
    market: str = Field(default="a", description="市场: a=A股, us=美股")
    enable_debate: bool = Field(default=True, description="是否开启辩论")


class ResearchTask(BaseModel):
    task_id: str
    status: str
    stock_symbol: str
    progress: float = 0.0
    report: Optional[str] = None
    events: list[dict] = []


@router.post("", response_model=ResearchTask)
async def create_research(request: ResearchRequest):
    """创建研报任务"""
    task_id = str(uuid.uuid4())[:8]

    task_data = {
        "task_id": task_id,
        "status": "queued",
        "stock_symbol": request.stock_symbol,
        "stock_name": request.stock_name,
        "market": request.market,
        "progress": 0.0,
        "report": None,
        "events": [],
    }
    _task_store[task_id] = task_data

    # 异步启动研究流程
    import asyncio

    asyncio.create_task(
        _run_research(
            task_id=task_id,
            stock_symbol=request.stock_symbol,
            stock_name=request.stock_name,
            market=request.market,
            enable_debate=request.enable_debate,
        )
    )

    return ResearchTask(**task_data)


@router.get("/{task_id}")
async def get_task(task_id: str):
    """查询任务状态"""
    task = _task_store.get(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    return task


@router.get("/{task_id}/report")
async def get_report(task_id: str):
    """获取最终研报"""
    task = _task_store.get(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    if task["status"] != "done":
        raise HTTPException(status_code=400, detail="研报尚未生成完成")
    return {"task_id": task_id, "report": task["report"]}


@router.get("/chart/{symbol}")
async def get_chart_data(symbol: str):
    """获取ECharts格式的K线数据"""
    from app.data.fetcher import fetcher as _f

    code = symbol.zfill(6)
    sina_sym = f"sh{code}" if code.startswith(("6", "9")) else f"sz{code}"
    hist = await _f.fetch_historical_prices(symbol, days=60)

    if "error" in hist:
        return {"error": hist["error"]}

    # ECharts candlestick format: [open, close, low, high]
    kline = []
    for i in range(len(hist.get("dates", []))):
        kline.append([
            hist["opens"][i],
            hist["closes"][i],
            hist["lows"][i],
            hist["highs"][i],
        ])

    return {
        "symbol": symbol,
        "dates": hist.get("dates", []),
        "kline": kline,
        "volumes": hist.get("volumes", []),
        "ma5": hist.get("ma5"),
        "ma10": hist.get("ma10"),
        "ma20": hist.get("ma20"),
    }


@router.get("/debug/data/{symbol}")
async def debug_data_sources(symbol: str, market: str = "a"):
    """诊断端点 — 查看每个数据源的返回结果"""
    from app.agents.data_collector import data_collector

    data = await data_collector.collect_stock_data(symbol, market)

    # 列出每个数据源的状态
    result = {"symbol": symbol, "sources": {}}

    for key in ["realtime", "financial", "history", "statements", "news"]:
        val = data.get(key, {})
        if isinstance(val, dict):
            has_data = bool(val) and "error" not in val
            keys = list(val.keys())[:10] if has_data else []
            err = val.get("error", "") if not has_data else ""
            result["sources"][key] = {
                "status": "ok" if has_data else ("empty" if not val else f"error: {err[:100]}"),
                "keys": keys,
            }
        elif isinstance(val, list):
            result["sources"][key] = {
                "status": f"ok ({len(val)} items)" if val else "empty",
            }

    result["context_len"] = len(data_collector.build_analysis_context(data))
    result["error_log"] = data.get("error_log", [])
    return result


@router.get("/stocks/search")
async def search_stocks(q: str = Query(..., min_length=1)):
    """股票代码/名称搜索 (简版，后续可接数据库)"""
    return {
        "query": q,
        "results": [
            {"symbol": q, "name": q, "market": "a"},
        ],
    }


@router.get("/history")
async def list_history(limit: int = 20):
    """列出历史任务"""
    tasks = sorted(_task_store.values(), key=lambda t: t.get("task_id", ""), reverse=True)
    result = []
    for t in tasks[:limit]:
        result.append({
            "task_id": t["task_id"],
            "stock_symbol": t["stock_symbol"],
            "stock_name": t.get("stock_name", ""),
            "status": t["status"],
            "progress": t["progress"],
            "report_preview": (t.get("report") or "")[:200],
        })
    return result


@router.delete("/history/{task_id}")
async def delete_task(task_id: str):
    """删除任务记录"""
    if task_id in _task_store:
        del _task_store[task_id]
        return {"ok": True}
    raise HTTPException(status_code=404, detail="任务不存在")


async def _run_research(
    task_id: str,
    stock_symbol: str,
    stock_name: str,
    market: str,
    enable_debate: bool,
):
    """后台运行研究流程"""
    import logging
    import traceback
    logger = logging.getLogger(__name__)

    task = _task_store.get(task_id)
    if not task:
        logger.error(f"Task {task_id} not found")
        return

    logger.info(f"Starting research task {task_id} for {stock_symbol}")
    task["status"] = "collecting"
    task["progress"] = 0.05

    # 进度回调 — 将 pipeline 内部状态实时同步到 REST task_store
    async def progress_callback(event: dict):
        event_type = event.get("type", "")
        phase = event.get("phase", "")

        if event_type == "phase":
            if phase == "collect":
                task["status"] = "collecting"
                task["progress"] = 0.1
            elif phase == "collect_done":
                task["progress"] = 0.2
            elif phase == "analyze":
                task["status"] = "analyzing"
                task["progress"] = 0.25
            elif phase == "debate":
                task["status"] = "debating"
                task["progress"] = 0.55
            elif phase == "synthesize":
                task["status"] = "synthesizing"
                task["progress"] = 0.8
        elif event_type == "agent_done":
            # 每完成一个分析师，进度 +0.07
            task["progress"] = min(task["progress"] + 0.07, 0.5)
        elif event_type == "debate_round":
            task["progress"] = min(task["progress"] + 0.1, 0.75)
        elif event_type == "report":
            task["progress"] = 0.95
        elif event_type == "done":
            task["status"] = "done"
            task["progress"] = 1.0
        elif event_type == "error":
            task["status"] = "error"
            task["error_message"] = event.get("message", "")

        # 保存事件到task，方便前端轮询
        task["events"].append(event)

    try:
        result = await orchestrator.run_full_pipeline(
            stock_symbol=stock_symbol,
            stock_name=stock_name,
            market=market,
            enable_debate=enable_debate,
            on_event=progress_callback,
        )

        task["status"] = result.get("status", "done")
        task["progress"] = result.get("progress", 1.0)
        task["report"] = result.get("final_report", "")
        task["error_message"] = result.get("error_message", "")
        logger.info(f"Task {task_id} completed with status: {task['status']}")

    except Exception as e:
        logger.error(f"Task {task_id} failed: {e}\n{traceback.format_exc()}")
        task["status"] = "error"
        task["error_message"] = str(e)
        task["progress"] = 0.0
