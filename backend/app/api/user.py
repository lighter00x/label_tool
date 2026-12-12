"""用户 API 路由"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.utils.decorators import get_current_user
from app.models.user import User
from app.schemas.user import UserResponse, UserProfileUpdate
from app.services.user_service import UserService

router = APIRouter(prefix="/api/user", tags=["user"])


@router.get("/profile", response_model=dict)
def get_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取个人资料（包含统计信息）"""
    statistics = UserService.get_user_statistics(db, current_user.id)

    return {
        "user": UserResponse.model_validate(current_user),
        "statistics": statistics
    }


@router.put("/profile", response_model=UserResponse)
def update_profile(
    profile_data: UserProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """更新个人资料"""
    if profile_data.real_name:
        UserService.update_user_profile(db, current_user.id, profile_data.real_name)

    current_user = UserService.get_user_by_id(db, current_user.id)
    return UserResponse.model_validate(current_user)
