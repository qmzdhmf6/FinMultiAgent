"""模型路由器 — 自动检测: 有API key用云端, 否则用本地Ollama"""

from enum import Enum
from typing import AsyncIterator

from app.core.config import get_settings
from app.models.cloud_client import cloud
from app.models.local_model import LocalModelClient

settings = get_settings()


class TaskType(str, Enum):
    NER = "ner"
    SENTIMENT = "sentiment"
    SUMMARY = "summary"
    DATA_CLEAN = "data_clean"
    ANALYSIS = "analysis"
    DEBATE = "debate"
    POLISH = "polish"
    REPORT = "report"
    EMBEDDING = "embedding"


class ModelRouter:
    """根据配置自动选择云端/本地模型"""

    def __init__(self):
        self.cloud = cloud
        self.local = LocalModelClient()
        self.mode = self._resolve_mode()
        print(f"[ModelRouter] Mode: {self.mode}  Provider: {settings.cloud_provider}")

    def _resolve_mode(self) -> str:
        mode = settings.model_mode
        if mode != "auto":
            return mode
        if self.cloud.is_available():
            return "cloud"
        return "local"

    @property
    def is_cloud(self) -> bool:
        return self.mode == "cloud" and self.cloud.is_available()

    def _is_local_task(self, task_type: TaskType) -> bool:
        return task_type in {TaskType.NER, TaskType.SENTIMENT, TaskType.SUMMARY, TaskType.DATA_CLEAN}

    async def chat(
        self, task_type: TaskType, messages: list[dict], temperature: float | None = None
    ) -> str:
        if self._is_local_task(task_type) or not self.is_cloud:
            return await self.local.chat(messages, temperature=temperature or 0.3)
        return await self.cloud.chat_complete(messages, temperature=temperature or 0.7)

    async def chat_stream(
        self, task_type: TaskType, messages: list[dict], temperature: float | None = None
    ) -> AsyncIterator[str]:
        if self._is_local_task(task_type) or not self.is_cloud:
            async for token in self.local.chat_stream(messages, temperature=temperature or 0.3):
                yield token
        else:
            async for token in self.cloud.chat(messages, temperature=temperature or 0.7):
                yield token

    async def extract_entities(self, text: str) -> dict:
        return await self.local.extract_entities(text)

    async def sentiment(self, text: str) -> dict:
        return await self.local.sentiment_analysis(text)

    async def summarize(self, text: str, max_length: int = 200) -> str:
        return await self.local.summarize(text, max_length)


router = ModelRouter()
