"""向量存储 — 基于 sklearn NearestNeighbors (Windows友好，零编译依赖)

生产环境可替换为 ChromaDB / Milvus (Docker部署)
"""

import json
import os
import pickle
import uuid
from pathlib import Path

import numpy as np
from sklearn.neighbors import NearestNeighbors

from app.core.config import get_settings

settings = get_settings()


class VectorStore:
    """轻量级向量存储 — 基于 sklearn + numpy，余弦相似度检索"""

    def __init__(self, collection_name: str = "financial_docs"):
        self.collection_name = collection_name
        self.persist_dir = Path(settings.chroma_persist_dir) / collection_name
        self.persist_dir.mkdir(parents=True, exist_ok=True)

        self.documents: list[str] = []
        self.embeddings: list[list[float]] = []
        self.metadatas: list[dict] = []
        self.ids: list[str] = []

        # 从磁盘加载已有数据
        self._load()

    def add_documents(
        self,
        texts: list[str],
        embeddings: list[list[float]],
        metadatas: list[dict] | None = None,
        ids: list[str] | None = None,
    ) -> list[str]:
        """批量添加文档"""
        ids = ids or [str(uuid.uuid4()) for _ in texts]
        metadatas = metadatas or [{} for _ in texts]

        self.documents.extend(texts)
        self.embeddings.extend(embeddings)
        self.metadatas.extend(metadatas)
        self.ids.extend(ids)

        self._save()
        return ids

    def add_document(
        self,
        text: str,
        embedding: list[float],
        metadata: dict | None = None,
        doc_id: str | None = None,
    ) -> str:
        """添加单个文档"""
        doc_id = doc_id or str(uuid.uuid4())
        self.add_documents([text], [embedding], [metadata or {}], [doc_id])
        return doc_id

    def search(
        self,
        query_embedding: list[float],
        top_k: int = 5,
        where: dict | None = None,
    ) -> list[dict]:
        """向量相似度检索 (余弦距离)"""
        if not self.embeddings:
            return []

        n_results = min(top_k, len(self.embeddings))

        # 使用 sklearn NearestNeighbors 进行余弦相似度检索
        emb_array = np.array(self.embeddings)
        query_array = np.array([query_embedding])

        # 归一化以支持余弦相似度
        emb_norm = emb_array / (np.linalg.norm(emb_array, axis=1, keepdims=True) + 1e-10)
        query_norm = query_array / (np.linalg.norm(query_array, axis=1, keepdims=True) + 1e-10)

        nn = NearestNeighbors(n_neighbors=n_results, metric="cosine")
        nn.fit(emb_array)
        distances, indices = nn.kneighbors(query_array)

        docs = []
        for i, idx in enumerate(indices[0]):
            if where:
                meta = self.metadatas[idx]
                if not all(meta.get(k) == v for k, v in where.items()):
                    continue

            docs.append({
                "text": self.documents[idx],
                "metadata": self.metadatas[idx],
                "distance": float(distances[0][i]),
            })

        return docs[:top_k]

    def delete_by_source(self, source: str):
        """按来源删除文档"""
        keep_indices = [
            i for i, meta in enumerate(self.metadatas)
            if meta.get("source") != source
        ]
        self.documents = [self.documents[i] for i in keep_indices]
        self.embeddings = [self.embeddings[i] for i in keep_indices]
        self.metadatas = [self.metadatas[i] for i in keep_indices]
        self.ids = [self.ids[i] for i in keep_indices]
        self._save()

    def count(self) -> int:
        return len(self.documents)

    def clear(self):
        """清空所有数据"""
        self.documents = []
        self.embeddings = []
        self.metadatas = []
        self.ids = []
        self._save()

    def get_all(self) -> dict:
        """获取所有文档 (用于 BM25 检索)"""
        return {
            "ids": self.ids,
            "documents": self.documents,
            "metadatas": self.metadatas,
        }

    # ─── 持久化 ───────────────────────────────────

    def _save(self):
        """保存到磁盘"""
        data = {
            "documents": self.documents,
            "embeddings": self.embeddings,
            "metadatas": self.metadatas,
            "ids": self.ids,
        }
        with open(self.persist_dir / "data.pkl", "wb") as f:
            pickle.dump(data, f)

    def _load(self):
        """从磁盘加载"""
        data_path = self.persist_dir / "data.pkl"
        if data_path.exists():
            try:
                with open(data_path, "rb") as f:
                    data = pickle.load(f)
                self.documents = data.get("documents", [])
                self.embeddings = data.get("embeddings", [])
                self.metadatas = data.get("metadatas", [])
                self.ids = data.get("ids", [])
            except Exception:
                pass  # 损坏则从空开始


# 全局单例
vector_store = VectorStore()
