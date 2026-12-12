"""应用配置文件"""
from pydantic_settings import BaseSettings
from typing import Optional
from pathlib import Path

# backend 根目录（配置文件位于 backend/app/config.py）
BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """应用配置"""
    # 数据库
    DATABASE_URL: str = "sqlite:///./data/database.db"

    # JWT认证（SECRET_KEY 从 .env 读取，生产环境务必修改）
    SECRET_KEY: str = "change-me-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440

    # 初始化演示账号（敏感值放 .env）
    INIT_ADMIN_USERNAME: str = "admin"
    INIT_ADMIN_PASSWORD: str = "change-me"
    INIT_ANNOTATOR_PASSWORD: str = "change-me"

    # 应用
    APP_NAME: str = "标注平台系统"
    DEBUG: bool = False

    # 服务监听地址
    BACKEND_HOST: str = "0.0.0.0"
    BACKEND_PORT: int = 8000

    # CORS 允许来源（逗号分隔）
    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:8080,http://localhost:3000"

    # 路径配置（支持绝对路径；相对路径以 backend 目录为基准）
    DATA_DIR: Optional[str] = None          # 数据根目录，默认 backend/data
    JSON_DIR: Optional[str] = None          # JSON 数据目录，默认 DATA_DIR/json_files
    PDF_DIR: Optional[str] = None           # PDF 上传目录，默认 DATA_DIR/uploads
    LOG_DIR: Optional[str] = None           # 日志目录，默认 backend/logs

    class Config:
        env_file = str(BASE_DIR / ".env")

    @staticmethod
    def _resolve_path(value: str) -> Path:
        path = Path(value)
        return path if path.is_absolute() else BASE_DIR / path

    @property
    def data_path(self) -> Path:
        return self._resolve_path(self.DATA_DIR) if self.DATA_DIR else BASE_DIR / "data"

    @property
    def json_files_path(self) -> Path:
        return self._resolve_path(self.JSON_DIR) if self.JSON_DIR else self.data_path / "json_files"

    @property
    def upload_path(self) -> Path:
        return self._resolve_path(self.PDF_DIR) if self.PDF_DIR else self.data_path / "uploads"

    @property
    def logs_path(self) -> Path:
        return self._resolve_path(self.LOG_DIR) if self.LOG_DIR else BASE_DIR / "logs"

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]


settings = Settings()
