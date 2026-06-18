"""统一云平台客户端 — 支持 DeepSeek / OpenAI / 自定义 OpenAI 兼容接口"""

import json
from typing import AsyncIterator

import httpx

from app.core.config import get_settings

settings = get_settings()

# 内置provider预设
PROVIDERS = {
    "deepseek": {
        "base_url": "https://api.deepseek.com/v1",
        "model": "deepseek-chat",
    },
    "openai": {
        "base_url": "https://api.openai.com/v1",
        "model": "gpt-4o-mini",
    },
    "bailian": {
        "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "model": "qwen-plus",
    },
    "custom": {
        "base_url": "",
        "model": "",
    },
}


class CloudClient:
    """统一云端LLM客户端 — OpenAI Chat Completions 兼容"""

    def __init__(self):
        self._runtime_api_key: str | None = None
        self._runtime_base_url: str | None = None
        self._runtime_model: str | None = None

    def set_runtime_config(self, api_key: str = "", base_url: str = "", model: str = ""):
        """运行时更新配置"""
        if api_key:
            self._runtime_api_key = api_key
        if base_url:
            self._runtime_base_url = base_url
        if model:
            self._runtime_model = model

    def clear_runtime_config(self):
        self._runtime_api_key = None
        self._runtime_base_url = None
        self._runtime_model = None

    @property
    def api_key(self) -> str:
        return self._runtime_api_key or settings.cloud_api_key

    @property
    def base_url(self) -> str:
        return self._runtime_base_url or settings.cloud_base_url

    @property
    def model(self) -> str:
        return self._runtime_model or settings.cloud_model

    @property
    def proxy(self) -> str | None:
        return settings.proxy_url if settings.use_proxy else None

    def is_available(self) -> bool:
        return bool(self.api_key and "sk-" in self.api_key)

    def _client(self) -> httpx.AsyncClient:
        kwargs = {"timeout": httpx.Timeout(120)}
        if self.proxy:
            kwargs["proxy"] = self.proxy
        return httpx.AsyncClient(**kwargs)

    async def chat(
        self,
        messages: list[dict],
        temperature: float = 0.7,
        stream: bool = True,
    ) -> AsyncIterator[str]:
        """流式对话"""
        url = f"{self.base_url}/chat/completions"
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "stream": True,
        }

        # 额外headers (百炼兼容模式需要)
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "Accept": "text/event-stream",
        }
        if settings.cloud_provider == "bailian":
            headers["Authorization"] = f"Bearer {self.api_key}"

        async with self._client() as client:
            async with client.stream("POST", url, json=payload, headers=headers) as resp:
                if resp.status_code != 200:
                    body = await resp.aread()
                    yield f"\n[API错误: {resp.status_code} - {body.decode()[:200]}]\n"
                    return

                async for line in resp.aiter_lines():
                    if line.startswith("data: "):
                        data_str = line[6:]
                        if data_str == "[DONE]":
                            break
                        try:
                            chunk = json.loads(data_str)
                            delta = chunk["choices"][0].get("delta", {})
                            content = delta.get("content", "")
                            if content:
                                yield content
                        except (json.JSONDecodeError, KeyError, IndexError):
                            continue

    async def chat_complete(
        self,
        messages: list[dict],
        temperature: float = 0.7,
    ) -> str:
        """非流式对话"""
        url = f"{self.base_url}/chat/completions"
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "stream": False,
        }

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        async with self._client() as client:
            resp = await client.post(url, json=payload, headers=headers)
            if resp.status_code == 200:
                data = resp.json()
                return data["choices"][0]["message"]["content"]
            return f"[API错误: {resp.status_code} - {resp.text[:300]}]"


# 全局单例
cloud = CloudClient()
