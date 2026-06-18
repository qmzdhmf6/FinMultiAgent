"""Ollama 本地模型客户端 — 用于辅助任务 (NER、数据清洗等)"""

from typing import AsyncIterator

import httpx
from ollama import AsyncClient

from app.core.config import get_settings

settings = get_settings()


class LocalModelClient:
    """Ollama 本地模型 — 用于低延迟、低成本的辅助任务"""

    def __init__(self):
        self.base_url = settings.ollama_base_url
        self.default_model = settings.ollama_model
        self.embedding_model = settings.ollama_embedding_model

    async def chat(
        self,
        messages: list[dict],
        model: str | None = None,
        temperature: float = 0.3,
    ) -> str:
        """非流式对话 — 本地模型用于结构化提取，不适合流式"""
        model = model or self.default_model
        client = AsyncClient(host=self.base_url)

        response = await client.chat(
            model=model,
            messages=messages,
            options={"temperature": temperature},
        )
        return response["message"]["content"]

    async def chat_stream(
        self,
        messages: list[dict],
        model: str | None = None,
        temperature: float = 0.3,
    ) -> AsyncIterator[str]:
        """流式对话"""
        model = model or self.default_model
        client = AsyncClient(host=self.base_url)

        stream = await client.chat(
            model=model,
            messages=messages,
            stream=True,
            options={"temperature": temperature},
        )
        async for chunk in stream:
            if chunk["message"].get("content"):
                yield chunk["message"]["content"]

    async def extract_entities(self, text: str) -> dict:
        """NER 实体抽取 — 从文本中提取金融实体"""
        prompt = f"""请从以下金融文本中提取实体信息，以JSON格式返回。
只返回JSON，不要其他内容。

文本：
{text[:3000]}

返回格式：
{{
    "companies": ["公司名1", "公司名2"],
    "persons": ["人名1"],
    "metrics": [{{"name": "指标名", "value": "数值", "unit": "单位"}}],
    "dates": ["日期1"],
    "events": ["事件描述1"]
}}"""

        response = await self.chat([{"role": "user", "content": prompt}])
        import json

        try:
            # 尝试提取 JSON 部分
            start = response.find("{")
            end = response.rfind("}") + 1
            return json.loads(response[start:end])
        except (json.JSONDecodeError, ValueError):
            return {
                "companies": [],
                "persons": [],
                "metrics": [],
                "dates": [],
                "events": [],
            }

    async def sentiment_analysis(self, text: str) -> dict:
        """情感分析 — 判断文本对目标的态度"""
        prompt = f"""请分析以下文本的金融情感倾向，以JSON格式返回。
只返回JSON，不要其他内容。

文本：
{text[:2000]}

返回格式：
{{"sentiment": "positive|negative|neutral", "confidence": 0.0-1.0, "reason": "简短理由"}}"""

        response = await self.chat([{"role": "user", "content": prompt}])
        import json

        try:
            start = response.find("{")
            end = response.rfind("}") + 1
            return json.loads(response[start:end])
        except (json.JSONDecodeError, ValueError):
            return {"sentiment": "neutral", "confidence": 0.5, "reason": "解析失败"}

    async def summarize(self, text: str, max_length: int = 200) -> str:
        """文本摘要 — 用于新闻标题/摘要生成"""
        prompt = f"请用不超过{max_length}字总结以下内容：\n\n{text[:4000]}"
        return await self.chat([{"role": "user", "content": prompt}])


# 全局单例
local_model = LocalModelClient()
