"""设置 API — 运行时切换云平台和API Key"""

from fastapi import APIRouter
from pydantic import BaseModel

from app.core.config import get_settings

router = APIRouter(prefix="/api/v1/settings", tags=["settings"])

settings = get_settings()

# 预设provider信息
PROVIDER_INFO = {
    "deepseek": {"name": "DeepSeek", "model": "deepseek-chat", "url": "https://api.deepseek.com/v1", "desc": "便宜好用，推荐"},
    "openai": {"name": "OpenAI", "model": "gpt-4o-mini", "url": "https://api.openai.com/v1", "desc": "需代理"},
    "bailian": {"name": "阿里云百炼", "model": "qwen-plus", "url": "https://dashscope.aliyuncs.com/compatible-mode/v1", "desc": "国内直连"},
    "custom": {"name": "自定义", "model": "", "url": "", "desc": "任意OpenAI兼容接口"},
}


class SettingsUpdate(BaseModel):
    provider: str = ""       # deepseek / openai / bailian / custom
    api_key: str = ""
    base_url: str = ""       # 自定义时必填
    model: str = ""          # 自定义时必填


@router.get("")
async def get_settings():
    """获取当前设置和可用provider列表"""
    from app.models.router import router as _r
    from app.models.cloud_client import cloud as _c

    return {
        "mode": _r.mode,
        "current_provider": settings.cloud_provider,
        "current_model": settings.cloud_model,
        "has_api_key": _c.is_available(),
        "providers": PROVIDER_INFO,
    }


@router.post("")
async def update_settings(body: SettingsUpdate):
    """更新云平台配置 (运行时生效)"""
    from app.models.router import router as _r
    from app.models.cloud_client import cloud as _c

    if body.provider and body.provider in PROVIDER_INFO:
        info = PROVIDER_INFO[body.provider]
        # 更新全局配置
        settings.cloud_provider = body.provider
        settings.cloud_base_url = body.base_url or info["url"]
        settings.cloud_model = body.model or info["model"]

        # 更新运行时客户端
        _c.set_runtime_config(
            api_key=body.api_key or "",
            base_url=body.base_url or info["url"],
            model=body.model or info["model"],
        )

    elif body.api_key:
        # 只更新key，不切换provider
        _c.set_runtime_config(api_key=body.api_key)

    # 重新检测模式
    _r.mode = _r._resolve_mode()

    return {
        "ok": True,
        "mode": _r.mode,
        "provider": settings.cloud_provider,
        "model": settings.cloud_model,
    }
