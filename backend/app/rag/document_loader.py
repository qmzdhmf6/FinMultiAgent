"""文档加载器 — 支持 PDF、HTML、TXT 等多种格式"""

import io
from pathlib import Path

import fitz  # PyMuPDF
from bs4 import BeautifulSoup


class Document:
    """文档数据结构"""

    def __init__(self, content: str, metadata: dict | None = None):
        self.content = content
        self.metadata = metadata or {}


class DocumentLoader:
    """多格式文档加载器"""

    @staticmethod
    async def load_pdf(file_path: str | Path) -> list[Document]:
        """加载 PDF 文件，按页拆分"""
        docs = []
        path = Path(file_path)

        with fitz.open(path) as pdf:
            for page_num, page in enumerate(pdf):
                text = page.get_text()
                if text.strip():
                    docs.append(
                        Document(
                            content=text,
                            metadata={
                                "source": str(path),
                                "page": page_num + 1,
                                "total_pages": len(pdf),
                                "type": "pdf",
                            },
                        )
                    )
        return docs

    @staticmethod
    async def load_pdf_bytes(data: bytes, filename: str = "upload.pdf") -> list[Document]:
        """从字节流加载 PDF (用于上传)"""
        docs = []
        with fitz.open(stream=data, filetype="pdf") as pdf:
            for page_num, page in enumerate(pdf):
                text = page.get_text()
                if text.strip():
                    docs.append(
                        Document(
                            content=text,
                            metadata={
                                "source": filename,
                                "page": page_num + 1,
                                "total_pages": len(pdf),
                                "type": "pdf",
                            },
                        )
                    )
        return docs

    @staticmethod
    async def load_html(html: str, url: str = "") -> Document:
        """加载 HTML 内容，提取正文"""
        soup = BeautifulSoup(html, "lxml")

        # 移除 script 和 style 标签
        for tag in soup(["script", "style", "nav", "footer", "header"]):
            tag.decompose()

        text = soup.get_text(separator="\n", strip=True)
        return Document(content=text, metadata={"source": url, "type": "html"})

    @staticmethod
    async def load_text(text: str, source: str = "inline") -> Document:
        """加载纯文本"""
        return Document(content=text, metadata={"source": source, "type": "text"})

    @staticmethod
    async def load_file(file_path: str | Path) -> list[Document]:
        """自动识别文件类型加载"""
        path = Path(file_path)
        suffix = path.suffix.lower()

        if suffix == ".pdf":
            return await DocumentLoader.load_pdf(path)
        elif suffix in (".html", ".htm"):
            with open(path, encoding="utf-8") as f:
                doc = await DocumentLoader.load_html(f.read(), str(path))
                return [doc]
        elif suffix in (".txt", ".md", ".csv"):
            with open(path, encoding="utf-8") as f:
                doc = await DocumentLoader.load_text(f.read(), str(path))
                return [doc]
        else:
            raise ValueError(f"不支持的文件类型: {suffix}")
