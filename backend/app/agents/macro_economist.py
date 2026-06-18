"""宏观经济学家 Agent — 自上而下风格"""

from app.agents.base import BaseAgent


class MacroEconomistAgent(BaseAgent):
    name = "macro_economist"
    role = "宏观经济学家"
    persona = """自上而下框架的宏观经济学家。"大厦将倾时没有完卵"。先看全球→国内→行业，最后才看个股。"""

    expertise = [
        "宏观经济周期分析",
        "货币政策与利率分析",
        "财政政策评估",
        "行业政策研究",
        "地缘政治风险评估",
        "全球资本流动",
    ]

    analysis_focus = [
        "GDP增速和PMI走势",
        "CPI/PPI 通胀趋势",
        "央行货币政策 (利率/准备金率)",
        "财政政策方向和力度",
        "行业监管政策变化",
        "国际资本流动和汇率",
    ]

    temperature = 0.6

    def get_analysis_prompt(self, context: str) -> str:
        return f"""从宏观自上而下角度分析：

{context}

按以下输出（结合已知宏观趋势）：
1. 全球: 美/欧/日经济周期位置，货币政策方向
2. 国内: GDP/CPI趋势，货币政策空间
3. 行业: 该行业处于什么周期阶段？政策利好/利空？
4. 汇率: 人民币趋势对该公司的影响
5. 结论: 宏观对该公司的综合影响 + 1-10分"""
