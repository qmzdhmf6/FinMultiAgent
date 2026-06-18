"""Agent 基类 — 定义所有分析师的统一接口"""

import json
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import AsyncIterator

from app.models.router import ModelRouter, TaskType

router = ModelRouter()


@dataclass
class AnalysisResult:
    """单个Agent的分析结果"""

    agent_name: str
    agent_role: str
    content: str
    key_points: list[str] = field(default_factory=list)
    confidence: float = 0.5
    data_sources: list[str] = field(default_factory=list)
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class DebateRound:
    """一轮辩论的结果"""

    round_number: int
    agent_name: str
    target_agent: str  # 质疑谁的结论
    criticism: str
    response: str | None = None  # 被质疑方的回应


class BaseAgent(ABC):
    """分析师Agent基类"""

    # 子类必须定义
    name: str = "base"
    role: str = "基础分析师"
    persona: str = ""
    expertise: list[str] = []
    analysis_focus: list[str] = []
    temperature: float = 0.7

    def __init__(self):
        self.conversation_history: list[dict] = []

    def build_system_prompt(self, context: str) -> str:
        """构建系统提示词 — 简短、数据驱动"""
        return f"""你是{self.role}。{self.persona}

## 专长
{', '.join(self.expertise)}

## 数据
{context}

## 规则
1. 每个结论必须引用上面数据中的**具体数字**，没有数据的维度明确说"数据不足"
2. 结尾用一行总结你的核心判断（格式: **判断: xxx**）
3. 简洁，不超过500字"""

    def build_debate_prompt(self, opponent_analysis: str, opponent_name: str) -> str:
        """辩论 — 找对方的数据漏洞或逻辑缺陷"""
        return f"""你是{self.role}。审视{opponent_name}的分析，找出1-2个具体问题（数据误读/逻辑漏洞/遗漏关键点），100字以内：

{opponent_analysis[:800]}"""

    def build_response_prompt(self, criticism: str, my_original: str) -> str:
        """回应质疑 — 承认或反驳"""
        return f"""质疑: {criticism}

简短回应(80字): 合理就承认修正，不合理就反驳。"""

    @abstractmethod
    def get_analysis_prompt(self, context: str) -> str:
        """构建分析阶段的用户提示词 — 子类实现"""
        ...

    async def analyze(self, context: str) -> AnalysisResult:
        """执行分析 — 非流式"""
        messages = [
            {"role": "system", "content": self.build_system_prompt(context)},
            {"role": "user", "content": self.get_analysis_prompt(context)},
        ]

        content = await router.chat(
            task_type=TaskType.ANALYSIS,
            messages=messages,
            temperature=self.temperature,
        )

        return AnalysisResult(
            agent_name=self.name,
            agent_role=self.role,
            content=content,
            key_points=self._extract_key_points(content),
            data_sources=self._extract_sources(content),
        )

    async def analyze_stream(self, context: str) -> AsyncIterator[str]:
        """执行分析 — 流式"""
        messages = [
            {"role": "system", "content": self.build_system_prompt(context)},
            {"role": "user", "content": self.get_analysis_prompt(context)},
        ]

        async for token in router.chat_stream(
            task_type=TaskType.ANALYSIS,
            messages=messages,
            temperature=self.temperature,
        ):
            yield token

    async def debate(self, opponent_analysis: str, opponent_name: str) -> str:
        """对其他分析师的观点进行质疑"""
        messages = [
            {
                "role": "system",
                "content": self.build_system_prompt("辩论模式：批判性审视其他分析师观点"),
            },
            {"role": "user", "content": self.build_debate_prompt(opponent_analysis, opponent_name)},
        ]

        return await router.chat(
            task_type=TaskType.DEBATE,
            messages=messages,
            temperature=0.8,  # 辩论时温度稍高，鼓励多样性
        )

    async def respond_to_criticism(self, criticism: str, my_original: str) -> str:
        """回应他人的质疑"""
        messages = [
            {"role": "system", "content": self.build_system_prompt("回应模式：理性回应质疑")},
            {"role": "user", "content": self.build_response_prompt(criticism, my_original)},
        ]

        return await router.chat(
            task_type=TaskType.DEBATE,
            messages=messages,
            temperature=0.5,
        )

    def _extract_key_points(self, content: str) -> list[str]:
        """从分析内容中提取关键点"""
        points = []
        for line in content.split("\n"):
            line = line.strip()
            # 识别以数字或符号开头的要点
            if line and (line[0].isdigit() or line.startswith(("-", "•", "*", "**"))):
                clean = line.lstrip("0123456789.-•*# ").strip()
                if len(clean) > 10:
                    points.append(clean)
        return points[:5]  # 最多5个要点

    def _extract_sources(self, content: str) -> list[str]:
        """提取分析中引用的数据源"""
        import re

        sources = []
        patterns = [
            r"来源[：:]\s*(\S+)",
            r"数据来源[：:]\s*(\S+)",
            r"根据(\S+?)数据",
        ]
        for pattern in patterns:
            sources.extend(re.findall(pattern, content))
        return list(set(sources))
