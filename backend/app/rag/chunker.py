"""智能文档分块器 — 支持语义分块和滑动窗口分块"""

import re
from typing import Callable

from app.core.config import get_settings
from app.rag.document_loader import Document

settings = get_settings()


class TextChunker:
    """文本分块器 — 多种策略"""

    def __init__(
        self,
        chunk_size: int | None = None,
        chunk_overlap: int | None = None,
    ):
        self.chunk_size = chunk_size or settings.chunk_size
        self.chunk_overlap = chunk_overlap or settings.chunk_overlap

    def chunk_fixed_size(self, text: str) -> list[str]:
        """固定大小分块 (滑动窗口)"""
        chunks = []
        start = 0
        while start < len(text):
            end = min(start + self.chunk_size, len(text))
            chunk = text[start:end]
            if chunk.strip():
                chunks.append(chunk)
            start += self.chunk_size - self.chunk_overlap
        return chunks

    def chunk_by_paragraph(self, text: str, max_chunk_size: int | None = None) -> list[str]:
        """按段落分块，合并短段落"""
        max_size = max_chunk_size or self.chunk_size
        paragraphs = re.split(r"\n\s*\n", text)

        chunks = []
        current = ""
        for para in paragraphs:
            para = para.strip()
            if not para:
                continue
            if len(current) + len(para) > max_size and current:
                chunks.append(current)
                current = para
            else:
                current = current + "\n\n" + para if current else para

        if current:
            chunks.append(current)
        return chunks

    def chunk_documents(self, documents: list[Document]) -> list[Document]:
        """对文档列表进行分块，保留元数据"""
        chunked = []
        for doc in documents:
            chunks = self.chunk_by_paragraph(doc.content)
            for i, chunk in enumerate(chunks):
                meta = {**doc.metadata, "chunk_index": i, "chunk_count": len(chunks)}
                chunked.append(Document(content=chunk, metadata=meta))
        return chunked

    def chunk_text(self, text: str, source: str = "inline") -> list[Document]:
        """对单文本分块"""
        doc = Document(content=text, metadata={"source": source, "type": "text"})
        return self.chunk_documents([doc])
