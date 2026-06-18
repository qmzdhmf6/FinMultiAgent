"""WebSocket 路由 — 实时推送辩论过程"""

import asyncio
import json

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.orchestration.debate_flow import orchestrator

router = APIRouter()


@router.websocket("/ws/research/{task_id}")
async def websocket_research(websocket: WebSocket, task_id: str):
    """WebSocket端点 — 实时流式推送研究进度和辩论过程

    客户端连接后发送启动参数:
    {
        "stock_symbol": "600000",
        "stock_name": "浦发银行",
        "market": "a",
        "enable_debate": true
    }
    """
    await websocket.accept()

    try:
        # 接收客户端启动参数
        data = await websocket.receive_text()
        params = json.loads(data)

        stock_symbol = params.get("stock_symbol", "")
        stock_name = params.get("stock_name", "")
        market = params.get("market", "a")
        enable_debate = params.get("enable_debate", True)

        if not stock_symbol:
            await websocket.send_json({"type": "error", "message": "缺少 stock_symbol"})
            await websocket.close()
            return

        # 启动流式研究流程
        stream = orchestrator.run_stream(
            stock_symbol=stock_symbol,
            stock_name=stock_name,
            market=market,
            enable_debate=enable_debate,
        )

        async for event in stream:
            # 推送事件到前端
            await websocket.send_json(event)

            # 如果是报告生成完毕，额外发送最终数据
            if event.get("type") == "report":
                await websocket.send_json({
                    "type": "final_report",
                    "content": event.get("content", ""),
                })

        # 发送完成信号
        await websocket.send_json({"type": "done", "message": "研究流程已完成"})

    except WebSocketDisconnect:
        pass  # 客户端断开
    except Exception as e:
        try:
            await websocket.send_json({"type": "error", "message": str(e)})
        except Exception:
            pass
    finally:
        try:
            await websocket.close()
        except Exception:
            pass


@router.websocket("/ws/debug")
async def websocket_debug(websocket: WebSocket):
    """调试用WebSocket — 测试连接"""
    await websocket.accept()
    await websocket.send_json({"type": "connected", "message": "WebSocket连接正常"})
    try:
        while True:
            data = await websocket.receive_text()
            await websocket.send_json({"type": "echo", "data": data})
    except WebSocketDisconnect:
        pass
