"""用户相关数据模式"""
from pydantic import BaseModel, Field, field_validator
from typing import Optional
from app.models.user import UserRole


class UserRegister(BaseModel):
    """用户注册请求"""
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=6, max_length=100)
    real_name: str = Field(..., min_length=2, max_length=50)

    @field_validator('username')
    @classmethod
    def username_alphanumeric(cls, v):
        assert v.isalnum(), "用户名必须是字母数字"
        return v


class UserLogin(BaseModel):
    """用户登陆请求"""
    username: str
    password: str


class UserResponse(BaseModel):
    """用户响应"""
    id: int
    username: str
    real_name: str
    role: UserRole
    is_active: bool

    class Config:
        from_attributes = True


class TokenResponse(BaseModel):
    """令牌响应"""
    access_token: str
    token_type: str
    user: UserResponse


class UserProfileUpdate(BaseModel):
    """用户资料更新"""
    real_name: Optional[str] = None


class PasswordChangeRequest(BaseModel):
    """密码修改请求"""
    old_password: str
    new_password: str = Field(..., min_length=6)
