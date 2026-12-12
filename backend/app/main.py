"""FastAPI 主应用程序"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.utils import get_openapi
from app.database import SessionLocal
from app.api import create_router
from app.config import settings
from app.services.init_service import init_demo_data, init_source_data
from app.services.background_tasks import start_background_tasks, stop_background_tasks
from app.middleware import LoggingMiddleware
from app.utils.logger import logger

# 创建FastAPI应用
app = FastAPI(
    title=settings.APP_NAME,
    description="基于FastAPI的标注平台系统",
    version="1.0.0"
)

# 配置OpenAPI安全方案 - 使自动生成的Swagger UI包含Authorize按钮
def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema

    openapi_schema = get_openapi(
        title=settings.APP_NAME,
        version="1.0.0",
        description="基于FastAPI的标注平台系统",
        routes=app.routes,
    )

    # 初始化components和securitySchemes
    if "components" not in openapi_schema:
        openapi_schema["components"] = {}
    if "securitySchemes" not in openapi_schema["components"]:
        openapi_schema["components"]["securitySchemes"] = {}

    # 定义安全认证方案 (Bearer Token)
    # openapi_schema["components"]["securitySchemes"]["Bearer"] = {
    #     "type": "http",
    #     "scheme": "bearer",
    #     "bearerFormat": "JWT",
    #     "description": "输入JWT令牌（不需要 'Bearer' 前缀）"
    # }

    # 为所有需要认证的路由添加安全要求
    for path, path_item in openapi_schema.get("paths", {}).items():
        # 排除不需要认证的端点
        if path in ["/", "/health", "/openapi.json", "/docs", "/docs/oauth2-redirect", "/redoc"]:
            continue

        # 对于认证路由，添加安全要求
        if "/auth/register" not in path and "/auth/login" not in path:
            for operation in path_item.values():
                if isinstance(operation, dict) and "responses" in operation:
                    if "security" not in operation:
                        operation["security"] = [{"Bearer": []}]

    app.openapi_schema = openapi_schema
    return app.openapi_schema

app.openapi = custom_openapi

# 日志中间件 - 记录所有HTTP请求
app.add_middleware(LoggingMiddleware)

# CORS配置 - 允许来自前端的请求（来源列表在 .env 中配置）
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# 启动事件：初始化演示数据和后台任务
@app.on_event("startup")
def startup_event():
    """应用启动事件"""
    logger.info("=" * 80)
    logger.info("🚀 应用启动中...")
    logger.info("=" * 80)

    try:
        db = SessionLocal()
        try:
            # 初始化演示数据（用户账户和统计信息）
            logger.info("📝 初始化演示数据...")
            init_demo_data(db)
            # 初始化源数据（从文件系统加载JSON和PDF数据）
            logger.info("📂 加载源数据...")
            init_source_data(db)
            logger.info("✓ 数据初始化完成")
        finally:
            db.close()
    except Exception as e:
        # 如果数据库连接失败，只记录警告，不中断启动
        logger.warning(f"⚠️ 初始化演示数据失败: {e}")

    # 启动后台文件扫描任务（每30秒扫描一次）
    try:
        start_background_tasks(scan_interval_seconds=300)
        logger.info("✓ 后台文件扫描任务已启动 (扫描间隔: 300秒)")
    except Exception as e:
        logger.warning(f"⚠️ 启动后台任务失败: {e}")

    logger.info("✓ 应用启动完成")
    logger.info("=" * 80)


# 关闭事件：清理资源
@app.on_event("shutdown")
def shutdown_event():
    """应用关闭事件"""
    logger.info("=" * 80)
    logger.info("🛑 应用关闭中...")
    try:
        stop_background_tasks()
        logger.info("✓ 后台文件扫描任务已停止")
    except Exception as e:
        logger.warning(f"⚠️ 停止后台任务失败: {e}")
    logger.info("✓ 应用已关闭")
    logger.info("=" * 80)


# 包含API路由
app.include_router(create_router())


@app.get("/")
def read_root():
    """根路由"""
    return {"message": "欢迎使用标注平台系统"}


@app.get("/health")
def health_check():
    """健康检查"""
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=settings.BACKEND_HOST, port=settings.BACKEND_PORT)
