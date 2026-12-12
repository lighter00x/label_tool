"""数据看板服务"""
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Dict, Any

from app.models.source_data import SourceData, DataStatus
from app.models.annotation import AnnotationStatistics, AnnotationStatus, AnnotationRecord
from app.models.user import User, UserRole


class DashboardService:
    """数据看板服务 - 提供统计和可视化数据"""

    @staticmethod
    def get_summary(db: Session) -> Dict[str, Any]:
        """
        获取数据统计摘要

        Returns:
            包含以下字段的字典：
            - total_source_data: 总数据量
            - total_annotated: 已标注数量
            - pending_count: 待标注数量
            - annotation_rate: 标注完成率（百分比）
        """
        total_source = db.query(func.count(SourceData.id)).scalar() or 0

        total_annotated = db.query(func.count(SourceData.id)).filter(
            SourceData.status.in_([DataStatus.ANNOTATED, DataStatus.APPROVED])
        ).scalar() or 0

        pending = db.query(func.count(SourceData.id)).filter(
            SourceData.status == DataStatus.PENDING
        ).scalar() or 0

        annotating = db.query(func.count(SourceData.id)).filter(
            SourceData.status == DataStatus.ANNOTATING
        ).scalar() or 0

        annotation_rate = round(
            (total_annotated / total_source * 100) if total_source > 0 else 0,
            2
        )

        return {
            "total_source_data": total_source,
            "total_annotated": total_annotated,
            "pending_count": pending,
            "annotating_count": annotating,
            "annotation_rate": annotation_rate
        }

    @staticmethod
    def get_user_statistics(db: Session) -> List[Dict[str, Any]]:
        """
        获取所有用户的标注统计（按标注记录实时汇总，避免计数漂移）

        Returns:
            用户统计列表，每个元素包含：
            - user_id
            - username
            - real_name
            - total_annotated
            - passed
            - rejected
            - revised_passed
        """
        # 获取所有标注员
        annotators = db.query(User).filter(
            User.role == UserRole.ANNOTATOR
        ).all()

        # 按用户和状态汇总标注记录
        rows = db.query(
            AnnotationRecord.annotator_id,
            AnnotationRecord.status,
            func.count(AnnotationRecord.id)
        ).group_by(
            AnnotationRecord.annotator_id,
            AnnotationRecord.status
        ).all()

        count_map: Dict[int, Dict[str, int]] = {}
        for annotator_id, record_status, count in rows:
            key = record_status.value if hasattr(record_status, "value") else str(record_status)
            count_map.setdefault(annotator_id, {})[key] = count

        result = []
        for annotator in annotators:
            counts = count_map.get(annotator.id, {})
            passed = counts.get("passed", 0)
            rejected = counts.get("rejected", 0)
            revised_passed = counts.get("revised_passed", 0)

            result.append({
                "user_id": annotator.id,
                "username": annotator.username,
                "real_name": annotator.real_name,
                "total_annotated": passed + rejected + revised_passed,
                "passed": passed,
                "rejected": rejected,
                "revised_passed": revised_passed
            })

        return result

    @staticmethod
    def get_chart_data(db: Session) -> Dict[str, Dict[str, Any]]:
        """
        获取图表数据（用于柱状图）

        Returns:
            包含三种类型图表数据的字典：
            - passed_data: 通过情况
            - rejected_data: 拒绝情况
            - revised_data: 修改后通过情况
        """
        # 获取用户统计数据
        user_stats = DashboardService.get_user_statistics(db)

        # 准备柱状图数据
        passed_data = {
            "categories": [u["username"] for u in user_stats],
            "values": [u["passed"] for u in user_stats]
        }

        rejected_data = {
            "categories": [u["username"] for u in user_stats],
            "values": [u["rejected"] for u in user_stats]
        }

        revised_data = {
            "categories": [u["username"] for u in user_stats],
            "values": [u["revised_passed"] for u in user_stats]
        }

        return {
            "passed_data": passed_data,
            "rejected_data": rejected_data,
            "revised_data": revised_data
        }

    @staticmethod
    def update_user_statistics(
        db: Session,
        user_id: int,
        status: AnnotationStatus
    ) -> None:
        """
        更新用户统计数据

        Args:
            db: 数据库会话
            user_id: 用户ID
            status: 标注状态
        """
        stats = db.query(AnnotationStatistics).filter(
            AnnotationStatistics.annotator_id == user_id
        ).first()

        if not stats:
            stats = AnnotationStatistics(annotator_id=user_id)
            db.add(stats)

        # 更新统计
        if status == AnnotationStatus.PASSED:
            stats.total_annotated += 1
            stats.passed += 1
        elif status == AnnotationStatus.REJECTED:
            stats.total_annotated += 1
            stats.rejected += 1
        elif status == AnnotationStatus.REVISED_PASSED:
            stats.total_annotated += 1
            stats.revised_passed += 1

        db.add(stats)
        db.commit()
