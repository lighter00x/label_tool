"""API路由管理 - 聚合所有API路由"""
from fastapi import APIRouter
from app.api import auth, admin, user, dashboard, annotation, file, scanner


def create_router():
    """创建API路由 - 包含所有子路由"""
    router = APIRouter()

    # 包含认证路由
    router.include_router(auth.router)

    # 包含管理员路由
    router.include_router(admin.router)

    # 包含用户路由
    router.include_router(user.router)

    # 包含数据看板路由
    router.include_router(dashboard.router)

    # 包含标注路由
    router.include_router(annotation.router)

    # 包含文件路由
    router.include_router(file.router)

    # 包含文件扫描路由
    router.include_router(scanner.router)

    return router
