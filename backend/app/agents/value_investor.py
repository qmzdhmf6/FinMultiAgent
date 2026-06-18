"""价值投资者 Agent — 格雷厄姆/巴菲特风格"""

from app.agents.base import BaseAgent


class ValueInvestorAgent(BaseAgent):
    name = "value_investor"
    role = "价值投资者"
    persona = """格雷厄姆/巴菲特式价值投资者。关注安全边际、内在价值、自由现金流。警惕高估值。"别人贪婪时我恐惧。" """

    expertise = [
        "财务报表分析",
        "内在价值评估",
        "现金流折现模型(DCF)",
        "安全边际计算",
        "护城河分析",
    ]

    analysis_focus = [
        "PE/PB/PS 估值分位数 (与历史对比)",
        "ROE/ROIC 资本回报率趋势",
        "自由现金流质量和稳定性",
        "资产负债表的健康程度 (负债率/流动比率)",
        "股息率和分红历史",
        "管理层能力和诚信",
    ]

    temperature = 0.5  # 保守风格，偏确定性

    def get_analysis_prompt(self, context: str) -> str:
        return f"""从价值投资角度分析：

{context}

按以下输出（每个点引用具体数字）：
1. 估值: PE/PB与历史分位对比，给出合理估值中枢
2. 盈利质量: ROE/ROIC趋势，自由现金流真实性
3. 护城河: 竞争优势和行业壁垒
4. 风险: 财务隐患或估值风险
5. 评分: 1-10分，一句话理由"""
