"""管理员 API 路由"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.utils.decorators import require_admin
from app.models.user import User
from app.services.user_service import UserService
from app.schemas.admin import (
    AdminUserCreate, AdminUserResponse, AdminUserCreateResponse,
    AdminPasswordChange, AdminUserStatusChange
)

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.post("/users", response_model=AdminUserCreateResponse)
def create_user(
    user_data: AdminUserCreate,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """创建用户（需要管理员权限）"""
    user, temp_password = UserService.create_user(
        db,
        username=user_data.username,
        real_name=user_data.real_name,
        role=user_data.role
    )

    return AdminUserCreateResponse(
        user=AdminUserResponse.model_validate(user),
        temporary_password=temp_password
    )


@router.get("/users", response_model=dict)
def list_users(
    skip: int = 0,
    limit: int = 100,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """获取用户列表（需要管理员权限）"""
    result = UserService.get_all_users(db, skip, limit)
    users = [AdminUserResponse.model_validate(u) for u in result["users"]]
    return {
        "users": users,
        "total": result["total"]
    }


@router.get("/users/{user_id}", response_model=AdminUserResponse)
def get_user(
    user_id: int,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """获取用户详情（需要管理员权限）"""
    user = UserService.get_user_by_id(db, user_id)
    return AdminUserResponse.model_validate(user)


@router.put("/users/{user_id}/password")
def change_user_password(
    user_id: int,
    password_data: AdminPasswordChange,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """修改用户密码（需要管理员权限）"""
    UserService.update_user_password(db, user_id, password_data.new_password)
    return {"message": "密码修改成功"}


@router.put("/users/{user_id}/status")
def change_user_status(
    user_id: int,
    status_data: AdminUserStatusChange,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """修改用户状态（启用/禁用）（需要管理员权限）"""
    UserService.update_user_status(db, user_id, status_data.is_active)
    return {"message": "用户状态已更新"}


@router.delete("/users/{user_id}")
def delete_user(
    user_id: int,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """删除用户（需要管理员权限）"""
    if user_id == admin_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="不能删除自己"
        )

    UserService.delete_user(db, user_id)
    return {"message": "用户已删除"}


@router.put("/users/{user_id}")
def update_user(
    user_id: int,
    user_data: dict,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """更新用户信息（需要管理员权限）"""
    user = UserService.get_user_by_id(db, user_id)

    if "real_name" in user_data:
        user.real_name = user_data["real_name"]

    db.add(user)
    db.commit()
    db.refresh(user)

    return AdminUserResponse.model_validate(user)
