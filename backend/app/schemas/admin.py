"""管理员相关数据模式"""
from pydantic import BaseModel, Field
from typing import Optional
from app.models.user import UserRole


class AdminUserCreate(BaseModel):
    """创建用户请求"""
    username: str = Field(..., min_length=3, max_length=50)
    real_name: str = Field(..., min_length=2, max_length=100)
    role: UserRole = UserRole.ANNOTATOR


class AdminUserResponse(BaseModel):
    """用户响应"""
    id: int
    username: str
    real_name: str
    role: UserRole
    is_active: bool

    class Config:
        from_attributes = True


class AdminUserCreateResponse(BaseModel):
    """创建用户响应 - 包含临时密码"""
    user: AdminUserResponse
    temporary_password: str


class AdminPasswordChange(BaseModel):
    """密码修改请求"""
    new_password: str = Field(..., min_length=6)


class AdminUserStatusChange(BaseModel):
    """用户状态变更"""
    is_active: bool
