"""数据看板 API 路由"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.utils.decorators import get_current_user
from app.models.user import User
from app.services.dashboard_service import DashboardService

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/summary")
def get_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取数据统计摘要"""
    return DashboardService.get_summary(db)


@router.get("/user-statistics")
def get_user_statistics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取用户标注统计"""
    return {
        "statistics": DashboardService.get_user_statistics(db)
    }


@router.get("/chart-data")
def get_chart_data(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取图表数据（用于可视化）"""
    return DashboardService.get_chart_data(db)
