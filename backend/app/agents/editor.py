"""主编 Agent — 汇总各方观点，生成最终研究报告"""

from app.agents.base import BaseAgent, AnalysisResult, router
from app.models.router import TaskType


class EditorAgent(BaseAgent):
    name = "editor"
    role = "研究主编"
    persona = """你是一位资深的研究主编，负责整合多路分析师的观点，形成一份完整、平衡、有深度的研究报告。
你的价值不在于提出新观点，而在于：
1. 发现不同分析师之间的一致点——这是高确定性的判断
2. 发现分析师之间的分歧点——这是市场存在不确定性的地方
3. 对每个观点给出置信度评估
4. 形成一份结构清晰、论据充分的研究报告

你始终保持中立客观，不偏向任何一派分析师，你的目标是呈现完整的图景而非推销某个观点。"""

    expertise = [
        "多维度信息整合",
        "观点交叉验证",
        "置信度评估",
        "研究报告撰写",
        "风险识别与汇总",
    ]

    analysis_focus = [
        "各方一致点和分歧点",
        "各维度的置信度评估",
        "全局风险汇总",
        "可操作的投资建议",
    ]

    temperature = 0.4  # 主编需要冷静客观

    def get_analysis_prompt(self, context: str) -> str:
        return f"""请整合以下多位分析师的观点，生成最终研究报告。

{context}

请按以下结构输出综合研究报告：

# {{股票名称}} 综合研究报告

## 一、研究摘要 (200字以内)
简明扼要概括本次研究的核心发现

## 二、多方观点汇总

### 2.1 基本面
| 维度 | 价值投资者观点 | 成长猎手观点 | 主编评注 |
|------|--------------|------------|---------|
| 估值 | ... | ... | ... |
| 盈利 | ... | ... | ... |
| 护城河 | ... | ... | ... |

### 2.2 技术面
(技术分析师的独立判断)

### 2.3 宏观面
(宏观经济学家的独立判断)

## 三、共识与分歧

### ✅ 多方共识 (高置信度)
列出所有分析师一致同意或相近的判断

### ⚡ 核心分歧 (不确定性来源)
列出分析师之间意见相反或明显不同的地方，分析分歧原因

## 四、综合评估

### 评分矩阵 (1-10分)
| 维度 | 评分 | 说明 |
|------|------|------|
| 估值吸引力 | X | ... |
| 成长性 | X | ... |
| 技术面 | X | ... |
| 宏观匹配度 | X | ... |
| **综合评分** | **X** | ... |

### 风险矩阵
| 风险类型 | 严重程度 | 概率 | 影响 |
|----------|---------|------|------|
| ... | 高/中/低 | X% | ... |

## 五、投资建议

- **投资评级**：(买入/增持/持有/减持/卖出)
- **目标价格区间**：XX - XX 元
- **投资期限建议**：短期/中期/长期
- **仓位建议**：X% 仓位
- **止损位**：XX 元

## 六、核心逻辑总结
用最精炼的语言总结本报告的投资逻辑链条

---
*免责声明：本报告由AI多智能体系统自动生成，不构成投资建议。投资有风险，入市需谨慎。*
"""

    async def synthesize(
        self,
        analyst_results: list[AnalysisResult],
        debate_transcript: str = "",
        stock_info: dict | None = None,
    ) -> str:
        """整合所有分析结果，生成最终研报"""
        context_parts = []

        stock_name = stock_info.get("name", "待分析标的") if stock_info else "待分析标的"
        context_parts.append(f"## 标的: {stock_name}\n")

        # 每个分析师只取前1200字摘要，控制总context在10k token以内
        for result in analyst_results:
            content = result.content
            if len(content) > 1500:
                content = content[:1500] + "\n...(内容已截断)\n"
            context_parts.append(
                f"### {result.agent_role} 的分析\n{content}\n"
            )

        if debate_transcript:
            # 辩论记录也截断
            debate_short = debate_transcript
            if len(debate_short) > 3000:
                debate_short = debate_short[:3000] + "\n...(辩论内容已截断)\n"
            context_parts.append(f"### 辩论记录\n{debate_short}\n")

        full_context = "\n---\n".join(context_parts)
        # 最终安全截断
        if len(full_context) > 12000:
            full_context = full_context[:12000] + "\n...(上下文已截断)"

        messages = [
            {"role": "system", "content": self.build_system_prompt(full_context)},
            {"role": "user", "content": self.get_analysis_prompt(full_context)},
        ]

        return await router.chat(
            task_type=TaskType.REPORT,
            messages=messages,
            temperature=self.temperature,
        )

    async def synthesize_stream(
        self,
        analyst_results: list[AnalysisResult],
        debate_transcript: str = "",
        stock_info: dict | None = None,
    ):
        """流式生成研报"""
        context_parts = []
        stock_name = stock_info.get("name", "待分析标的") if stock_info else "待分析标的"
        context_parts.append(f"## 标的: {stock_name}\n")

        for result in analyst_results:
            context_parts.append(
                f"### {result.agent_role} 的分析\n{result.content}\n"
            )

        if debate_transcript:
            context_parts.append(f"### 辩论记录\n{debate_transcript}\n")

        full_context = "\n---\n".join(context_parts)

        messages = [
            {"role": "system", "content": self.build_system_prompt(full_context)},
            {"role": "user", "content": self.get_analysis_prompt(full_context)},
        ]

        async for token in router.chat_stream(
            task_type=TaskType.REPORT,
            messages=messages,
            temperature=self.temperature,
        ):
            yield token
