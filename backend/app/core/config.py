"""核心配置管理 — 使用 pydantic-settings 统一管理所有配置项"""

import os
from pathlib import Path
from functools import lru_cache

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """应用配置，支持环境变量覆盖"""

    # ─── 应用基础 ──────────────────────────────────
    app_name: str = "FinMultiAgent"
    app_version: str = "0.1.0"
    debug: bool = True
    project_root: Path = Path(__file__).parent.parent.parent

    # ─── 数据库 ────────────────────────────────────
    database_url: str = "sqlite+aiosqlite:///finma.db"
    redis_url: str = "redis://localhost:6379/0"

    # ─── 运行模式 ───────────────────────────────────
    # "auto" = 有API key用云端, 否则用本地Ollama
    # "cloud" = 强制用云端API
    # "local" = 强制用本地Ollama
    model_mode: str = "auto"

    # ─── 云平台选择 ─────────────────────────────────
    # deepseek | openai | bailian | custom
    cloud_provider: str = "deepseek"
    cloud_api_key: str = ""  # 在前端设置或.env中配置
    cloud_base_url: str = "https://api.deepseek.com/v1"
    cloud_model: str = "deepseek-chat"
    # 自定义provider时的额外配置
    cloud_extra_headers: str = ""  # JSON格式, 如 {"X-Title": "FinMA"}

    # ─── 本地模型 (Ollama) ─────────────────────────
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5:7b"  # 4060 8GB 可运行
    ollama_embedding_model: str = "nomic-embed-text"

    # ─── 代理配置 ──────────────────────────────────
    proxy_url: str = "http://127.0.0.1:7897"
    use_proxy: bool = True

    # ─── 外部 API (可选, 通过代理访问) ──────────────
    openai_api_key: str = ""
    anthropic_api_key: str = ""

    # ─── 应用参数 ──────────────────────────────────
    max_debate_rounds: int = 2
    max_search_results: int = 10
    chunk_size: int = 800
    chunk_overlap: int = 100
    request_timeout: int = 120

    # ─── CORS ──────────────────────────────────────
    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://localhost:3000",
        "http://127.0.0.1:5173",
    ]

    # ─── ChromaDB ──────────────────────────────────
    chroma_persist_dir: str = "./chroma_data"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
