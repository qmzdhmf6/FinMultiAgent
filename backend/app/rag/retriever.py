"""混合检索器 — 向量检索 + BM25 关键词检索 + Rerank"""

from rank_bm25 import BM25Okapi

from app.rag.embedder import embedder
from app.rag.vector_store import vector_store


class HybridRetriever:
    """混合检索器 — 结合语义和关键词检索"""

    def __init__(self, top_k: int = 10, semantic_weight: float = 0.7):
        self.top_k = top_k
        self.semantic_weight = semantic_weight

    async def retrieve(
        self,
        query: str,
        top_k: int | None = None,
        filter_source: str | None = None,
    ) -> list[dict]:
        """执行混合检索"""
        k = top_k or self.top_k

        # 1. 语义检索
        query_embedding = await embedder.embed_text(query)
        where = {"source": filter_source} if filter_source else None
        semantic_results = await self._semantic_search(query_embedding, k * 2, where)

        # 2. BM25 关键词检索 (如果有足够文档)
        all_docs = self._get_all_documents()
        bm25_results = self._bm25_search(query, all_docs, k) if len(all_docs) > 5 else []

        # 3. 融合 & 重排序
        fused = self._reciprocal_rank_fusion(semantic_results, bm25_results, k)
        return fused

    async def _semantic_search(
        self,
        query_embedding: list[float],
        top_k: int,
        where: dict | None = None,
    ) -> list[dict]:
        """语义向量检索"""
        return vector_store.search(query_embedding, top_k=top_k, where=where)

    def _bm25_search(self, query: str, documents: list[dict], top_k: int) -> list[dict]:
        """BM25 关键词检索"""
        # 分词 (简单空格分词，中文需要 jieba)
        import jieba

        tokenized_corpus = [list(jieba.cut(doc["text"])) for doc in documents]
        bm25 = BM25Okapi(tokenized_corpus)

        query_tokens = list(jieba.cut(query))
        scores = bm25.get_scores(query_tokens)

        # 按分数排序
        scored = sorted(
            zip(documents, scores), key=lambda x: x[1], reverse=True
        )
        return [doc for doc, score in scored[:top_k] if score > 0]

    def _get_all_documents(self) -> list[dict]:
        """获取所有已索引文档 (用于BM25)"""
        results = vector_store.get_all()
        docs = []
        if results["documents"]:
            for i, text in enumerate(results["documents"]):
                docs.append({
                    "text": text,
                    "metadata": results["metadatas"][i] if results["metadatas"] else {},
                })
        return docs

    def _reciprocal_rank_fusion(
        self,
        semantic_results: list[dict],
        bm25_results: list[dict],
        top_k: int,
    ) -> list[dict]:
        """RRF 融合 — 合并语义和关键词检索结果"""
        if not bm25_results:
            return semantic_results[:top_k]

        # 为每个文档计算 RRF 分数
        scores: dict[str, float] = {}
        doc_map: dict[str, dict] = {}

        for rank, doc in enumerate(semantic_results):
            key = doc["text"][:100]  # 用文本前100字符作为key
            scores[key] = scores.get(key, 0) + self.semantic_weight / (60 + rank)
            doc_map[key] = doc

        for rank, doc in enumerate(bm25_results):
            key = doc["text"][:100]
            scores[key] = scores.get(key, 0) + (1 - self.semantic_weight) / (60 + rank)
            if key not in doc_map:
                doc_map[key] = doc

        # 排序取 top_k
        sorted_keys = sorted(scores.keys(), key=lambda k: scores[k], reverse=True)
        return [doc_map[key] for key in sorted_keys[:top_k]]


# 全局单例
retriever = HybridRetriever()
