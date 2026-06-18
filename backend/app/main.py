"""FastAPI 应用入口"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.api.research import router as research_router
from app.api.websocket import router as ws_router
from app.api.settings_api import router as settings_router

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时
    from app.core.database import init_db

    init_db()
    print(f"[OK] {settings.app_name} v{settings.app_version} started")
    print(f"   API: http://localhost:8000/docs")
    print(f"   Cloud: {settings.cloud_provider} / {settings.cloud_model}")
    print(f"   Local: {settings.ollama_model}")

    yield

    # 关闭时
    print("[BYE] App shutdown")


# 创建 FastAPI 应用
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="金融研报多智能体协作系统 — 多AI分析师辩论生成深度研报",
    lifespan=lifespan,
)

# CORS 中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(research_router)
app.include_router(ws_router)
app.include_router(settings_router)


@app.get("/")
async def root():
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "docs": "/docs",
        "status": "running",
    }


@app.get("/health")
async def health_check():
    """健康检查 + 模型状态"""
    import platform
    from app.models.router import router as _router

    # 检测本地模型是否可用
    local_ok = False
    try:
        import httpx
        async with httpx.AsyncClient(timeout=5) as c:
            r = await c.get(f"{settings.ollama_base_url}/api/tags")
            local_ok = r.status_code == 200
    except Exception:
        pass

    health = {
        "status": "ok",
        "python": platform.python_version(),
        "mode": _router.mode,
        "models": {
            "cloud": {
                "provider": settings.cloud_provider,
                "model": settings.cloud_model,
                "available": _router.is_cloud,
            },
            "local": {
                "provider": "Ollama",
                "model": settings.ollama_model,
                "available": local_ok,
            },
        },
    }

    try:
        from app.core.redis import check_redis
        health["redis"] = await check_redis()
    except Exception:
        health["redis"] = False

    return health
