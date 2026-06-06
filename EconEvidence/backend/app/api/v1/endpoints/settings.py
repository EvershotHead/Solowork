"""Settings endpoint – return non-sensitive application settings."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.core.config import Settings, get_settings

router = APIRouter()


class AppSettingsResponse(BaseModel):
    """Non-sensitive application settings."""

    model_config = {"from_attributes": True}

    app_name: str = Field(description="应用名称")
    app_env: str = Field(description="运行环境")
    api_v1_prefix: str = Field(description="API v1 前缀")
    max_upload_size_mb: int = Field(description="最大上传文件大小(MB)")
    allowed_upload_extensions: list[str] = Field(description="允许的上传文件扩展名")
    semantic_search_provider: str = Field(description="语义搜索提供者")
    url_import_timeout_seconds: int = Field(description="URL导入超时时间(秒)")
    url_import_max_size_mb: int = Field(description="URL导入最大文件大小(MB)")


@router.get("", response_model=AppSettingsResponse)
async def get_settings_endpoint(
    settings: Settings = Depends(get_settings),
) -> AppSettingsResponse:
    """Get current non-sensitive application settings."""
    return AppSettingsResponse(
        app_name=settings.APP_NAME,
        app_env=settings.APP_ENV,
        api_v1_prefix=settings.API_V1_PREFIX,
        max_upload_size_mb=settings.MAX_UPLOAD_SIZE_MB,
        allowed_upload_extensions=settings.ALLOWED_UPLOAD_EXTENSIONS,
        semantic_search_provider=settings.SEMANTIC_SEARCH_PROVIDER,
        url_import_timeout_seconds=settings.URL_IMPORT_TIMEOUT_SECONDS,
        url_import_max_size_mb=settings.URL_IMPORT_MAX_SIZE_MB,
    )
