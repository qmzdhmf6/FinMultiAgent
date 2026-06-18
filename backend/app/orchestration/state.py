"""辩论流程状态定义 — LangGraph 的核心状态管理"""

from typing import Annotated, Any, TypedDict
from operator import add


class DebateState(TypedDict):
    """辩论流程的全局状态"""

    # 输入
    stock_symbol: str
    stock_name: str
    market: str  # "a" | "us"

    # 数据采集
    data_package: dict
    analysis_context: str

    # 分析结果 (并行阶段)
    analysis_results: list[dict]  # [{agent_name, role, content}, ...]

    # 辩论阶段
    debate_round: int
    debate_history: Annotated[list[dict], add]  # 累积辩论记录
    debate_pairs: list[tuple[int, int]]  # [(critic_idx, target_idx), ...]

    # 主编阶段
    final_report: str

    # 流程控制
    status: str  # "collecting" | "analyzing" | "debating" | "synthesizing" | "done" | "error"
    error_message: str
    progress: float  # 0.0 ~ 1.0
    stream_events: Annotated[list[str], add]  # 用于WebSocket推送的事件


def create_initial_state(
    stock_symbol: str,
    stock_name: str = "",
    market: str = "a",
) -> DebateState:
    """创建初始状态"""
    return DebateState(
        stock_symbol=stock_symbol,
        stock_name=stock_name,
        market=market,
        data_package={},
        analysis_context="",
        analysis_results=[],
        debate_round=1,
        debate_history=[],
        debate_pairs=[],
        final_report="",
        status="collecting",
        error_message="",
        progress=0.0,
        stream_events=[f"开始研究 {stock_symbol}...\n"],
    )
