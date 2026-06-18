"""辩论流程编排 — 使用 LangGraph 管理 multi-agent 协作流程

流程:
1. 数据采集 → 2. 并行分析 → 3. 交叉辩论 → 4. 主编汇总 → 5. 生成报告
"""

import asyncio
import logging
from datetime import datetime

from app.agents.value_investor import ValueInvestorAgent
from app.agents.growth_hunter import GrowthHunterAgent
from app.agents.technical_analyst import TechnicalAnalystAgent
from app.agents.macro_economist import MacroEconomistAgent
from app.agents.editor import EditorAgent
from app.agents.data_collector import data_collector
from app.agents.base import AnalysisResult
from app.orchestration.state import DebateState, create_initial_state

logger = logging.getLogger(__name__)


class ResearchOrchestrator:
    """研究流程编排器 — 协调多Agent完成整套研究流程"""

    def __init__(self):
        # 初始化所有Agent
        self.value_investor = ValueInvestorAgent()
        self.growth_hunter = GrowthHunterAgent()
        self.technical_analyst = TechnicalAnalystAgent()
        self.macro_economist = MacroEconomistAgent()
        self.editor = EditorAgent()
        self.data_collector = data_collector

        self.analysts = [
            self.value_investor,
            self.growth_hunter,
            self.technical_analyst,
            self.macro_economist,
        ]

    async def run_full_pipeline(
        self,
        stock_symbol: str,
        stock_name: str = "",
        market: str = "a",
        enable_debate: bool = True,
        debate_rounds: int = 2,
        on_event: callable = None,
    ) -> dict:
        """运行完整的研究流程

        Args:
            stock_symbol: 股票代码
            stock_name: 股票名称 (可选)
            market: 市场 (a/us)
            enable_debate: 是否开启辩论环节
            debate_rounds: 辩论轮数
            on_event: 事件回调 (用于WebSocket推送)

        Returns:
            dict 包含完整的研究结果
        """
        state = create_initial_state(stock_symbol, stock_name, market)

        try:
            # ─── 阶段1: 数据采集 ───
            state = await self._phase_collect(state, on_event)

            # ─── 阶段2: 并行分析 ───
            state = await self._phase_analyze(state, on_event)

            # ─── 阶段3: 交叉辩论 ───
            if enable_debate:
                state = await self._phase_debate(state, on_event, debate_rounds)

            # ─── 阶段4: 主编汇总 ───
            state = await self._phase_synthesize(state, on_event)

            state["status"] = "done"
            state["progress"] = 1.0
            if on_event:
                await on_event({"type": "done", "message": "研究完成!"})

        except Exception as e:
            logger.exception("研究流程出错")
            state["status"] = "error"
            state["error_message"] = str(e)
            if on_event:
                await on_event({"type": "error", "message": str(e)})

        return dict(state)

    async def _phase_collect(self, state: DebateState, on_event=None) -> DebateState:
        """阶段1: 数据采集"""
        state["status"] = "collecting"
        state["progress"] = 0.1

        if on_event:
            await on_event({
                "type": "phase",
                "phase": "collect",
                "message": f"📡 正在采集 {state['stock_symbol']} 的相关数据...",
            })

        data_package = await self.data_collector.collect_stock_data(
            state["stock_symbol"], state["market"]
        )
        state["data_package"] = data_package
        state["analysis_context"] = self.data_collector.build_analysis_context(data_package)
        state["progress"] = 0.18

        # ── RAG: 索引本次采集数据 ──
        try:
            from app.rag.embedder import embedder as _embedder
            from app.rag.vector_store import vector_store as _vs
            from app.rag.chunker import TextChunker

            chunker = TextChunker()
            chunks = chunker.chunk_text(
                state["analysis_context"],
                source=f"stock:{state['stock_symbol']}:{state.get('stock_name', '')}"
            )
            if chunks:
                texts = [c.content for c in chunks]
                embeddings = await _embedder.embed_texts(texts)
                _vs.add_documents(texts, embeddings, [c.metadata for c in chunks])
                logger.info(f"RAG indexed {len(chunks)} chunks for {state['stock_symbol']}")
        except Exception as e:
            logger.warning(f"RAG indexing skipped: {e}")

        # ── RAG: 检索历史相关研报 ──
        try:
            from app.rag.retriever import retriever as _retriever
            rag_docs = await _retriever.retrieve(
                f"{state['stock_symbol']} {state.get('stock_name', '')} 财务分析 投资研究",
                top_k=3
            )
            if rag_docs:
                rag_text = "\n\n## 历史相关研究 (RAG检索)\n"
                for i, doc in enumerate(rag_docs):
                    rag_text += f"\n### 参考资料{i+1}\n{doc['text'][:500]}\n"
                state["analysis_context"] += rag_text
                if on_event:
                    await on_event({
                        "type": "phase", "phase": "rag_done",
                        "message": f"📚 RAG检索到 {len(rag_docs)} 篇相关文档",
                    })
        except Exception as e:
            logger.warning(f"RAG retrieval skipped: {e}")

        state["progress"] = 0.2

        if on_event:
            await on_event({
                "type": "phase",
                "phase": "collect_done",
                "message": f"✅ 数据采集完成 (新闻{len(data_package.get('news', []))}条)",
            })

        return state

    async def _phase_analyze(self, state: DebateState, on_event=None) -> DebateState:
        """阶段2: 四个分析师并行分析"""
        state["status"] = "analyzing"
        state["progress"] = 0.2

        if on_event:
            await on_event({
                "type": "phase",
                "phase": "analyze",
                "message": "🔍 四位分析师开始独立分析...",
            })

        context = state["analysis_context"]

        # 并行运行四个分析师
        async def run_analyst(agent):
            if on_event:
                await on_event({
                    "type": "agent_start",
                    "agent": agent.name,
                    "role": agent.role,
                    "message": f"🤔 {agent.role} 正在分析...",
                })

            result = await agent.analyze(context)

            if on_event:
                await on_event({
                    "type": "agent_done",
                    "agent": agent.name,
                    "role": agent.role,
                    "message": f"✅ {agent.role} 分析完成",
                    "content": result.content,
                    "key_points": result.key_points,
                })

            return result

        results: list[AnalysisResult] = await asyncio.gather(
            *[run_analyst(agent) for agent in self.analysts]
        )

        state["analysis_results"] = [
            {
                "agent_name": r.agent_name,
                "agent_role": r.agent_role,
                "content": r.content,
                "key_points": r.key_points,
                "confidence": r.confidence,
                "data_sources": r.data_sources,
            }
            for r in results
        ]
        state["progress"] = 0.5

        return state

    async def _phase_debate(
        self, state: DebateState, on_event=None, max_rounds: int = 2
    ) -> DebateState:
        """阶段3: 交叉辩论 — 并行化质疑和回应 (2轮→约30秒)"""
        state["status"] = "debating"

        if on_event:
            await on_event({
                "type": "phase",
                "phase": "debate",
                "message": "Cross-debate started — analysts challenging each other...",
            })

        results = state["analysis_results"]

        for round_num in range(1, max_rounds + 1):
            state["debate_round"] = round_num
            state["progress"] = 0.5 + (round_num / max_rounds) * 0.2

            if on_event:
                await on_event({
                    "type": "debate_round", "round": round_num,
                    "message": f"Debate round {round_num}...",
                })

            # ── 并行发起所有质疑 (4个LLM调用同时进行) ──
            async def make_criticism(i: int) -> dict:
                critic_idx = i
                target_idx = (i + 1) % len(results)
                critic_agent = self.analysts[critic_idx]
                target_agent = self.analysts[target_idx]
                target_data = results[target_idx]

                if on_event:
                    await on_event({
                        "type": "debate_critic",
                        "critic": critic_agent.name, "critic_role": critic_agent.role,
                        "target": target_agent.name, "target_role": target_agent.role,
                        "message": f"{critic_agent.role} → {target_agent.role}",
                    })

                criticism = await critic_agent.debate(
                    target_data["content"], target_data["agent_role"]
                )
                return {
                    "critic_idx": critic_idx, "target_idx": target_idx,
                    "critic_agent": critic_agent.name, "critic_role": critic_agent.role,
                    "target_agent": target_agent.name, "target_role": target_agent.role,
                    "criticism": criticism, "target_content": target_data["content"],
                    "target_agent_obj": target_agent,
                }

            criticism_results = await asyncio.gather(
                *[make_criticism(i) for i in range(len(results))]
            )

            # 通知前端所有质疑完成
            for cr in criticism_results:
                if on_event:
                    await on_event({
                        "type": "debate_criticism",
                        "critic": cr["critic_agent"], "target": cr["target_agent"],
                        "content": cr["criticism"],
                    })

            # ── 并行发起所有回应 (4个LLM调用同时进行) ──
            async def make_response(cr: dict) -> dict:
                response = await cr["target_agent_obj"].respond_to_criticism(
                    cr["criticism"], cr["target_content"]
                )
                cr["response"] = response
                return cr

            criticism_results = await asyncio.gather(
                *[make_response(cr) for cr in criticism_results]
            )

            # 通知+记录
            for cr in criticism_results:
                if on_event:
                    await on_event({
                        "type": "debate_response",
                        "responder": cr["target_agent"],
                        "content": cr["response"],
                    })
                state["debate_history"].append({
                    "round": round_num,
                    "critic_agent": cr["critic_agent"], "critic_role": cr["critic_role"],
                    "target_agent": cr["target_agent"], "target_role": cr["target_role"],
                    "criticism": cr["criticism"], "response": cr["response"],
                })
                state["debate_pairs"].append((cr["critic_idx"], cr["target_idx"]))

        return state

    async def _phase_synthesize(self, state: DebateState, on_event=None) -> DebateState:
        """阶段4: 主编汇总生成报告"""
        state["status"] = "synthesizing"
        state["progress"] = 0.8

        if on_event:
            await on_event({
                "type": "phase",
                "phase": "synthesize",
                "message": "📝 主编正在整合各方观点，生成研究报告...",
            })

        # 转换分析结果
        analyst_results = [
            AnalysisResult(
                agent_name=r["agent_name"],
                agent_role=r["agent_role"],
                content=r["content"],
                key_points=r.get("key_points", []),
            )
            for r in state["analysis_results"]
        ]

        # 构建辩论记录文本
        debate_text = ""
        for entry in state["debate_history"]:
            debate_text += (
                f"\n### 第{entry['round']}轮: {entry['critic_role']} → {entry['target_role']}\n\n"
                f"**质疑:**\n{entry['criticism']}\n\n"
                f"**回应:**\n{entry['response']}\n"
            )

        stock_info = {
            "name": state.get("stock_name", state["stock_symbol"]),
        }

        # 生成报告
        report = await self.editor.synthesize(
            analyst_results=analyst_results,
            debate_transcript=debate_text,
            stock_info=stock_info,
        )

        state["final_report"] = report
        state["progress"] = 1.0

        if on_event:
            await on_event({
                "type": "report",
                "message": "📄 研究报告已生成!",
                "content": report,
            })

        return state

    async def run_stream(
        self,
        stock_symbol: str,
        stock_name: str = "",
        market: str = "a",
        enable_debate: bool = True,
    ):
        """流式运行研究流程 — 适合WebSocket场景"""
        on_event_queue: asyncio.Queue = asyncio.Queue()

        async def event_callback(event):
            await on_event_queue.put(event)

        # 在后台任务中运行pipeline
        task = asyncio.create_task(
            self.run_full_pipeline(
                stock_symbol=stock_symbol,
                stock_name=stock_name,
                market=market,
                enable_debate=enable_debate,
                on_event=event_callback,
            )
        )

        # 逐事件产出
        while not task.done() or not on_event_queue.empty():
            try:
                event = await asyncio.wait_for(on_event_queue.get(), timeout=0.1)
                yield event
            except asyncio.TimeoutError:
                continue

        # 确保获取最终结果
        await task
        # 清空剩余事件
        while not on_event_queue.empty():
            yield await on_event_queue.get()


# 全局单例
orchestrator = ResearchOrchestrator()
