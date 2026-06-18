"""Embedding 服务 — 默认本地 Ollama，备选百炼"""

import httpx

from app.core.config import get_settings

settings = get_settings()


class Embedder:
    """Embedding — 优先本地 Ollama (免费)"""

    def __init__(self):
        self.use_bailian = False  # 百炼已欠费，关闭

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """批量向量化"""
        return await self._embed_local(texts)

    async def embed_text(self, text: str) -> list[float]:
        results = await self.embed_texts([text])
        return results[0]

    async def _embed_local(self, texts: list[str]) -> list[list[float]]:
        """Ollama 本地 embedding"""
        embeddings = []
        async with httpx.AsyncClient(timeout=30) as client:
            for text in texts:
                resp = await client.post(
                    f"{settings.ollama_base_url}/api/embeddings",
                    json={"model": settings.ollama_embedding_model, "prompt": text},
                )
                if resp.status_code == 200:
                    embeddings.append(resp.json()["embedding"])
                else:
                    # 如果Ollama不可用，返回零向量兜底
                    embeddings.append([0.0] * 768)
        return embeddings


# 全局单例
embedder = Embedder()
