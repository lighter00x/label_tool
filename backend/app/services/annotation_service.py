from sqlalchemy.orm import Session
from sqlalchemy import and_, or_
from app.models.annotation import (
    AnnotationRecord, AnnotationStatus, AnnotationStatistics
)
from app.models.source_data import SourceData, DataStatus
from app.models.user import User
from app.services.file_service import FileService
from app.services.dashboard_service import DashboardService
from fastapi import HTTPException, status
import json
from datetime import datetime
from typing import Dict, Any, Optional, List
from pathlib import Path

class AnnotationService:
    """标注服务类"""

    @staticmethod
    def get_next_annotation_task(db: Session, annotator_id: int) -> Optional[Dict[str, Any]]:
        """获取下一个待标注任务（优先恢复本人未提交的草稿）"""
        # 先清理过期的锁
        AnnotationService.cleanup_expired_locks(db)

        # 优先恢复该用户尚未提交的草稿，避免重复创建标注记录
        draft_record = db.query(AnnotationRecord).join(
            SourceData, AnnotationRecord.source_data_id == SourceData.id
        ).filter(
            AnnotationRecord.annotator_id == annotator_id,
            AnnotationRecord.status == AnnotationStatus.DRAFT,
            SourceData.status.in_([DataStatus.PENDING, DataStatus.ANNOTATING]),
            or_(
                SourceData.locked_by.is_(None),
                SourceData.locked_by == annotator_id
            )
        ).order_by(AnnotationRecord.updated_at.desc()).first()

        if draft_record:
            source = draft_record.source_data
            pdf_url = f"/api/annotation/pdf/{source.id}" if source.pdf_path else None
            return {
                "source_data_id": source.id,
                "title": source.title,
                "json_data": draft_record.annotated_data or draft_record.original_data,
                "pdf_url": pdf_url,
                "record_id": draft_record.id,
                "is_revision": draft_record.revision_count > 0,
            }

        # 被打回的记录优先让原标注员以“二次修改”方式继续，避免生成重复记录
        rejected_record = db.query(AnnotationRecord).join(
            SourceData, AnnotationRecord.source_data_id == SourceData.id
        ).filter(
            AnnotationRecord.annotator_id == annotator_id,
            AnnotationRecord.status == AnnotationStatus.REJECTED,
            SourceData.status == DataStatus.PENDING,
            or_(
                SourceData.locked_by.is_(None),
                SourceData.locked_by == annotator_id
            )
        ).order_by(AnnotationRecord.updated_at.desc()).first()

        if rejected_record:
            source = rejected_record.source_data
            pdf_url = f"/api/annotation/pdf/{source.id}" if source.pdf_path else None
            return {
                "source_data_id": source.id,
                "title": source.title,
                "json_data": rejected_record.annotated_data or rejected_record.original_data,
                "pdf_url": pdf_url,
                "record_id": rejected_record.id,
                "is_revision": True,
            }

        # 查询待标注且未被锁定的源数据
        pending_data = db.query(SourceData).filter(
            and_(
                SourceData.status == DataStatus.PENDING,
                or_(
                    SourceData.is_locked == False,
                    SourceData.locked_by == annotator_id
                )
            )
        ).first()

        if not pending_data:
            return None

        # 加载JSON数据
        json_data = FileService.load_json_file(pending_data.file_path)

        # 生成PDF URL（如果存在PDF文件）
        # PDF通过API端点加载，而不是直接文件路径
        pdf_url = None
        if pending_data.pdf_path:
            pdf_url = f"/api/annotation/pdf/{pending_data.id}"
        return {
            "source_data_id": pending_data.id,
            "title": pending_data.title,
            "json_data": json_data,
            "pdf_url": pdf_url,
            "record_id": None,  # 新标注
            "is_revision": False,
        }

    @staticmethod
    def create_annotation_record(
        db: Session,
        source_data_id: int,
        annotator_id: int,
        original_data: Dict[str, Any]
    ) -> AnnotationRecord:
        """创建标注记录"""
        record = AnnotationRecord(
            source_data_id=source_data_id,
            annotator_id=annotator_id,
            original_data=original_data,
            annotated_data=original_data.copy(),  # 初始时相同
            status=AnnotationStatus.DRAFT
        )

        db.add(record)
        db.commit()
        db.refresh(record)

        # 更新源数据状态
        source_data = db.query(SourceData).filter(
            SourceData.id == source_data_id
        ).first()
        if source_data:
            source_data.status = DataStatus.ANNOTATING
            db.add(source_data)
            db.commit()

        return record

    @staticmethod
    def save_annotation(
        db: Session,
        record_id: int,
        annotated_data: Dict[str, Any],
        annotations: Optional[Dict[str, Any]] = None
    ) -> AnnotationRecord:
        """保存标注数据（草稿）"""
        record = db.query(AnnotationRecord).filter(
            AnnotationRecord.id == record_id
        ).first()

        if not record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="标注记录不存在"
            )

        if record.status != AnnotationStatus.DRAFT:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="该标注已提交，不能继续保存"
            )

        # 计算修改详情
        if annotations is None:
            annotations = AnnotationService._compute_changes(
                record.original_data,
                annotated_data
            )

        record.annotated_data = annotated_data
        record.annotations = annotations
        record.status = AnnotationStatus.DRAFT
        record.updated_at = datetime.utcnow()

        db.add(record)
        db.commit()
        db.refresh(record)

        return record

    @staticmethod
    def submit_annotation(
        db: Session,
        record_id: int,
        action: str  # 'passed', 'rejected', 'pending'
    ) -> AnnotationRecord:
        """提交标注数据"""
        record = db.query(AnnotationRecord).filter(
            AnnotationRecord.id == record_id
        ).first()

        if not record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="标注记录不存在"
            )

        if record.status != AnnotationStatus.DRAFT:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="该标注已提交，请勿重复提交"
            )

        # 映射操作到状态
        status_mapping = {
            'passed': AnnotationStatus.PASSED,
            'rejected': AnnotationStatus.REJECTED,
            'pending': AnnotationStatus.PENDING
        }

        if action not in status_mapping:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="无效的操作"
            )

        record.status = status_mapping[action]
        record.submitted_at = datetime.utcnow()
        record.updated_at = datetime.utcnow()

        db.add(record)
        db.flush()

        # 更新源数据状态
        source_data = db.query(SourceData).filter(
            SourceData.id == record.source_data_id
        ).first()

        if action in ['passed', 'rejected', 'pending']:
            if source_data:
                source_data.status = DataStatus.ANNOTATED
                db.add(source_data)

        # 更新统计数据
        if action in ['passed', 'rejected']:
            DashboardService.update_user_statistics(
                db,
                record.annotator_id,
                record.status
            )

        db.commit()
        db.refresh(record)

        return record

    @staticmethod
    def review_annotation(
        db: Session,
        record_id: int,
        action: str
    ) -> AnnotationRecord:
        """管理员审核待审核状态的标注"""
        record = db.query(AnnotationRecord).filter(
            AnnotationRecord.id == record_id
        ).first()

        if not record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="标注记录不存在"
            )

        if record.status != AnnotationStatus.PENDING:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="只能审核待审核状态的标注"
            )

        if action not in ('passed', 'rejected'):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="无效的审核操作"
            )

        record.status = (
            AnnotationStatus.PASSED if action == 'passed' else AnnotationStatus.REJECTED
        )
        record.updated_at = datetime.utcnow()

        source_data = db.query(SourceData).filter(
            SourceData.id == record.source_data_id
        ).first()

        if source_data:
            source_data.status = (
                DataStatus.APPROVED if action == 'passed' else DataStatus.PENDING
            )
            if action == 'rejected':
                source_data.is_locked = False
                source_data.locked_by = None
                source_data.locked_at = None
            db.add(source_data)

        DashboardService.update_user_statistics(
            db,
            record.annotator_id,
            record.status
        )

        db.add(record)
        db.commit()
        db.refresh(record)

        return record

    @staticmethod
    def delete_annotation(
        db: Session,
        record_id: int,
        current_user: User
    ) -> bool:
        """删除标注记录（草稿或不通过状态）"""
        record = db.query(AnnotationRecord).filter(
            AnnotationRecord.id == record_id
        ).first()

        if not record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="标注记录不存在"
            )

        if current_user.role != "admin" and record.annotator_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="无权删除他人的标注"
            )

        if record.status not in (AnnotationStatus.DRAFT, AnnotationStatus.REJECTED):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="只能删除草稿或不通过的标注"
            )

        source_data = db.query(SourceData).filter(
            SourceData.id == record.source_data_id
        ).first()

        if source_data:
            source_data.status = DataStatus.PENDING
            if source_data.locked_by == record.annotator_id:
                source_data.is_locked = False
                source_data.locked_by = None
                source_data.locked_at = None
            db.add(source_data)

        db.delete(record)
        db.commit()
        return True

    @staticmethod
    def get_annotation_history(
        db: Session,
        annotator_id: int,
        skip: int = 0,
        limit: int = 100
    ) -> tuple[List[Dict[str, Any]], int]:
        """获取用户标注历史"""
        records = db.query(AnnotationRecord).filter(
            AnnotationRecord.annotator_id == annotator_id
        ).order_by(
            AnnotationRecord.created_at.desc()
        ).offset(skip).limit(limit).all()

        total = db.query(AnnotationRecord.__table__.columns[0]).filter(
            AnnotationRecord.annotator_id == annotator_id
        ).count()

        history = []
        for record in records:
            source_data = db.query(SourceData).filter(
                SourceData.id == record.source_data_id
            ).first()

            history.append({
                "record_id": record.id,
                "source_data_id": record.source_data_id,
                "title": source_data.title if source_data else "未知",
                "status": record.status,
                "created_at": record.created_at.isoformat(),
                "submitted_at": record.submitted_at.isoformat() if record.submitted_at else None,
                "revision_count": record.revision_count
            })

        return history, total

    @staticmethod
    def get_all_annotation_history(
        db: Session,
        skip: int = 0,
        limit: int = 100
    ) -> tuple[List[Dict[str, Any]], int]:
        """获取所有用户的标注历史（仅管理员）"""
        records = db.query(AnnotationRecord).order_by(
            AnnotationRecord.created_at.desc()
        ).offset(skip).limit(limit).all()

        total = db.query(AnnotationRecord).count()

        history = []
        for record in records:
            source_data = db.query(SourceData).filter(
                SourceData.id == record.source_data_id
            ).first()

            annotator = db.query(User).filter(
                User.id == record.annotator_id
            ).first()

            history.append({
                "record_id": record.id,
                "source_data_id": record.source_data_id,
                "title": source_data.title if source_data else "未知",
                "status": record.status,
                "created_at": record.created_at.isoformat(),
                "submitted_at": record.submitted_at.isoformat() if record.submitted_at else None,
                "revision_count": record.revision_count,
                "annotator_id": record.annotator_id,
                "annotator_name": annotator.real_name if annotator else "未知"
            })

        return history, total

    @staticmethod
    def get_annotation_detail(
        db: Session,
        record_id: int,
        current_user: User
    ) -> Dict[str, Any]:
        """获取标注详情（管理员可查看任意记录，标注员只能查看自己的记录）"""
        query = db.query(AnnotationRecord).filter(
            AnnotationRecord.id == record_id
        )

        if current_user.role != "admin":
            query = query.filter(AnnotationRecord.annotator_id == current_user.id)

        record = query.first()

        if not record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="标注记录不存在"
            )

        source_data = db.query(SourceData).filter(
            SourceData.id == record.source_data_id
        ).first()

        annotator = db.query(User).filter(
            User.id == record.annotator_id
        ).first()

        # 生成PDF URL（如果存在）
        pdf_url = None
        if source_data and source_data.pdf_path:
            pdf_url = f"/api/annotation/pdf/{source_data.id}"

        return {
            "record_id": record.id,
            "source_data_id": record.source_data_id,
            "title": source_data.title if source_data else "未知",
            "original_data": record.original_data,
            "annotated_data": record.annotated_data,
            "annotations": record.annotations,
            "status": record.status,
            "revision_count": record.revision_count,
            "pdf_url": pdf_url,
            "annotator_name": annotator.real_name if annotator else None,
            "created_at": record.created_at.isoformat() if record.created_at else None,
            "submitted_at": record.submitted_at.isoformat() if record.submitted_at else None,
        }

    @staticmethod
    def revise_annotation(
        db: Session,
        record_id: int,
        annotator_id: int,
        revised_data: Dict[str, Any]
    ) -> AnnotationRecord:
        """二次修改标注"""
        record = db.query(AnnotationRecord).filter(
            and_(
                AnnotationRecord.id == record_id,
                AnnotationRecord.annotator_id == annotator_id
            )
        ).first()

        if not record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="标注记录不存在"
            )

        if record.status == AnnotationStatus.PENDING:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="待审核的标注不能修改"
            )

        # 计算修改详情
        annotations = AnnotationService._compute_changes(
            record.original_data,
            revised_data
        )

        # 只有从已提交状态进入修改时才累计修改次数
        if record.status != AnnotationStatus.DRAFT:
            record.revision_count += 1

        record.annotated_data = revised_data
        record.annotations = annotations
        record.status = AnnotationStatus.DRAFT
        record.updated_at = datetime.utcnow()
        record.submitted_at = None  # 重置提交时间

        db.add(record)
        db.commit()
        db.refresh(record)

        return record

    @staticmethod
    def submit_revised_annotation(
        db: Session,
        record_id: int,
        annotator_id: int
    ) -> AnnotationRecord:
        """提交修改后的标注"""
        record = db.query(AnnotationRecord).filter(
            and_(
                AnnotationRecord.id == record_id,
                AnnotationRecord.annotator_id == annotator_id
            )
        ).first()

        if not record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="标注记录不存在"
            )

        if record.status != AnnotationStatus.DRAFT:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="只能提交修改后的草稿"
            )

        record.status = AnnotationStatus.REVISED_PASSED
        record.submitted_at = datetime.utcnow()
        record.updated_at = datetime.utcnow()

        db.add(record)
        db.flush()

        # 修改后通过，源数据标记为已通过
        source_data = db.query(SourceData).filter(
            SourceData.id == record.source_data_id
        ).first()
        if source_data:
            source_data.status = DataStatus.APPROVED
            db.add(source_data)

        # 更新统计数据
        DashboardService.update_user_statistics(
            db,
            record.annotator_id,
            record.status
        )

        db.commit()
        db.refresh(record)

        return record

    @staticmethod
    def _compute_changes(original: Dict[str, Any], modified: Dict[str, Any]) -> Dict[str, Any]:
        """计算修改详情"""
        changes = {}

        def compare_dict(orig, mod, path=""):
            if isinstance(orig, dict) and isinstance(mod, dict):
                all_keys = set(orig.keys()) | set(mod.keys())
                for key in all_keys:
                    new_path = f"{path}.{key}" if path else key

                    if key not in mod:
                        changes[new_path] = f"{orig[key]} -> [删除]"
                    elif key not in orig:
                        changes[new_path] = f"[新增] -> {mod[key]}"
                    elif orig[key] != mod[key]:
                        if isinstance(orig[key], dict) and isinstance(mod[key], dict):
                            compare_dict(orig[key], mod[key], new_path)
                        else:
                            changes[new_path] = f"{orig[key]} -> {mod[key]}"

        compare_dict(original, modified)
        return changes if changes else None

    @staticmethod
    def check_duplicate_annotation(
        db: Session,
        source_data_id: int,
        annotator_id: int
    ) -> Optional[AnnotationRecord]:
        """检查是否已有标注记录"""
        existing = db.query(AnnotationRecord).filter(
            and_(
                AnnotationRecord.source_data_id == source_data_id,
                AnnotationRecord.annotator_id == annotator_id,
                AnnotationRecord.status != AnnotationStatus.DRAFT
            )
        ).first()

        return existing

    @staticmethod
    def acquire_lock(
        db: Session,
        source_data_id: int,
        annotator_id: int
    ) -> bool:
        """获取数据锁（悲观锁）"""
        source_data = db.query(SourceData).filter(
            SourceData.id == source_data_id
        ).with_for_update().first()

        if not source_data:
            return False

        # 检查是否已被他人锁定
        if source_data.is_locked and source_data.locked_by != annotator_id:
            return False

        # 获取锁
        source_data.is_locked = True
        source_data.locked_by = annotator_id
        source_data.locked_at = datetime.utcnow()
        source_data.status = DataStatus.ANNOTATING

        db.add(source_data)
        db.commit()

        return True

    @staticmethod
    def release_lock(
        db: Session,
        source_data_id: int,
        annotator_id: int
    ) -> bool:
        """释放数据锁"""
        source_data = db.query(SourceData).filter(
            SourceData.id == source_data_id
        ).first()

        if not source_data:
            return False

        # 只有锁的拥有者才能释放
        if source_data.locked_by != annotator_id:
            return False

        source_data.is_locked = False
        source_data.locked_by = None
        source_data.locked_at = None

        db.add(source_data)
        db.commit()

        return True

    @staticmethod
    def cleanup_expired_locks(
        db: Session,
        timeout_minutes: int = 30
    ) -> int:
        """清理过期的锁（防止因异常退出导致死锁）"""
        from datetime import timedelta

        cutoff_time = datetime.utcnow() - timedelta(minutes=timeout_minutes)

        # 查找过期的锁
        expired_locks = db.query(SourceData).filter(
            and_(
                SourceData.is_locked == True,
                SourceData.locked_at < cutoff_time
            )
        ).all()

        count = 0
        for source_data in expired_locks:
            source_data.is_locked = False
            source_data.locked_by = None
            source_data.locked_at = None
            # 标注中的任务因超时释放后应重新回到待标注队列
            if source_data.status == DataStatus.ANNOTATING:
                source_data.status = DataStatus.PENDING
            db.add(source_data)
            count += 1

        if count > 0:
            db.commit()

        return count
