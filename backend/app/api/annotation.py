from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from app.database import get_db
from app.utils.decorators import get_current_user, require_annotator, require_admin
from app.models.user import User
from app.models.annotation import AnnotationRecord, AnnotationStatus
from app.models.source_data import SourceData, DataStatus
from app.services.annotation_service import AnnotationService
from app.services.file_service import FileService
from app.schemas.annotation import (
    AnnotationDataRequest, AnnotationSubmitRequest,
    AnnotationHistoryItem, AnnotationDetailResponse,
    NextTaskResponse, AnnotationRecordResponse
)
from app.schemas.common import MessageResponse
from app.utils.logger import logger, log_annotation_action, log_file_operation, log_info
from typing import List
from datetime import datetime
from pathlib import Path


router = APIRouter(prefix="/api/annotation", tags=["annotation"])


@router.get("/next", response_model=NextTaskResponse)
def get_next_task(
    current_user: User = Depends(require_annotator),
    db: Session = Depends(get_db)
):
    """获取下一个标注任务"""
    log_info(f"用户请求下一个标注任务", user_id=current_user.id, username=current_user.username)

    task = AnnotationService.get_next_annotation_task(db, current_user.id)

    if not task:
        log_info(f"没有待标注的任务", user_id=current_user.id)
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="没有待标注的任务"
        )

    # 尝试获取数据锁
    lock_acquired = AnnotationService.acquire_lock(
        db,
        task["source_data_id"],
        current_user.id
    )

    if not lock_acquired:
        log_info(f"数据已被其他用户锁定", user_id=current_user.id, source_id=task["source_data_id"])
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="该数据正在被其他用户标注，请稍后重试"
        )

    # 创建标注记录（如果是恢复已有草稿则直接使用）
    if task.get("record_id") is None:
        record = AnnotationService.create_annotation_record(
            db,
            task["source_data_id"],
            current_user.id,
            task["json_data"]
        )
        task["record_id"] = record.id
    else:
        log_info(f"恢复未提交的标注草稿", user_id=current_user.id, record_id=task["record_id"])

    log_annotation_action("获取任务", current_user.id, task["source_data_id"], task["record_id"])
    return NextTaskResponse(**task)


@router.put("/save/{record_id}", response_model=AnnotationRecordResponse)
def save_annotation(
    record_id: int,
    data: AnnotationDataRequest,
    current_user: User = Depends(require_annotator),
    db: Session = Depends(get_db)
):
    """保存标注（草稿）"""
    # 先检查权限
    check_record = db.query(AnnotationRecord).filter(
        AnnotationRecord.id == record_id
    ).first()

    if not check_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="标注记录不存在"
        )

    if check_record.annotator_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="无权修改他人的标注"
        )

    record = AnnotationService.save_annotation(
        db,
        record_id,
        data.annotated_data,
        data.annotations
    )

    return AnnotationRecordResponse.model_validate(record)


@router.put("/submit/{record_id}", response_model=dict)
def submit_annotation(
    record_id: int,
    request: AnnotationSubmitRequest,
    current_user: User = Depends(require_annotator),
    db: Session = Depends(get_db)
):
    """提交标注"""
    # 获取记录验证权限
    record = db.query(AnnotationRecord).filter(
        AnnotationRecord.id == record_id
    ).first()

    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="标注记录不存在"
        )

    if record.annotator_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="无权修改他人的标注"
        )

    # 提交标注
    submitted_record = AnnotationService.submit_annotation(
        db,
        record_id,
        request.action
    )

    # 释放数据锁
    AnnotationService.release_lock(
        db,
        record.source_data_id,
        current_user.id
    )

    # 获取下一个任务
    next_task = AnnotationService.get_next_annotation_task(db, current_user.id)

    return {
        "record_id": submitted_record.id,
        "status": submitted_record.status,
        "next_source_id": next_task["source_data_id"] if next_task else None,
        "message": "提交成功"
    }


@router.get("/history", response_model=dict)
def get_annotation_history(
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(require_annotator),
    db: Session = Depends(get_db)
):
    """获取标注历史"""
    # 检查用户角色：管理员获取所有历史，标注员只获取自己的
    if current_user.role == "admin":
        history, total = AnnotationService.get_all_annotation_history(
            db,
            skip,
            limit
        )
    else:
        history, total = AnnotationService.get_annotation_history(
            db,
            current_user.id,
            skip,
            limit
        )

    return {
        "history": history,
        "total": total
    }


@router.get("/detail/{record_id}", response_model=AnnotationDetailResponse)
def get_annotation_detail(
    record_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取标注详情（管理员可查看任意记录，标注员只能查看自己的记录）"""
    detail = AnnotationService.get_annotation_detail(
        db,
        record_id,
        current_user
    )

    return AnnotationDetailResponse(**detail)


@router.put("/revise/{record_id}", response_model=AnnotationRecordResponse)
def revise_annotation(
    record_id: int,
    data: AnnotationDataRequest,
    current_user: User = Depends(require_annotator),
    db: Session = Depends(get_db)
):
    """二次修改标注"""
    record = AnnotationService.revise_annotation(
        db,
        record_id,
        current_user.id,
        data.annotated_data
    )

    return AnnotationRecordResponse.model_validate(record)


@router.put("/revise/{record_id}/submit", response_model=MessageResponse)
def submit_revised_annotation(
    record_id: int,
    current_user: User = Depends(require_annotator),
    db: Session = Depends(get_db)
):
    """提交修改后的标注"""
    record = AnnotationService.submit_revised_annotation(
        db,
        record_id,
        current_user.id
    )

    return MessageResponse(message="修改后的标注已提交")


@router.put("/reject/{record_id}", response_model=MessageResponse)
def reject_annotation_by_admin(
    record_id: int,
    request: AnnotationSubmitRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    管理员打回标注（标注员重新标注）

    权限: 仅管理员
    参数:
        - record_id: 标注记录ID
        - request: 包含action字段（通常为'rejected'）

    返回: 消息
    """
    # 检查权限：只有管理员才能打回
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="只有管理员才能打回标注"
        )

    # 获取记录
    record = db.query(AnnotationRecord).filter(
        AnnotationRecord.id == record_id
    ).first()

    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="标注记录不存在"
        )

    # 检查状态：只能打回已通过或修改后通过的标注
    if record.status not in [AnnotationStatus.PASSED, AnnotationStatus.REVISED_PASSED]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="只能打回已通过或修改后通过的标注"
        )

    # 更新记录状态为待标注（标注员需要重新标注）
    record.status = AnnotationStatus.REJECTED
    record.updated_at = datetime.utcnow()

    db.add(record)
    db.commit()
    db.refresh(record)

    # 更新源数据状态回到待标注
    source_data = db.query(SourceData).filter(
        SourceData.id == record.source_data_id
    ).first()

    if source_data:
        source_data.status = DataStatus.PENDING
        db.add(source_data)
        db.commit()

    return MessageResponse(message="已打回标注，标注员需要重新标注")


@router.put("/review/{record_id}", response_model=MessageResponse)
def review_annotation(
    record_id: int,
    request: AnnotationSubmitRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """管理员审核待审核状态的标注（通过/不通过）"""
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="只有管理员才能审核标注"
        )

    AnnotationService.review_annotation(db, record_id, request.action)
    return MessageResponse(message="审核完成")


@router.delete("/{record_id}", response_model=MessageResponse)
def delete_annotation(
    record_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """删除标注记录（只能删除草稿或不通过的标注）"""
    AnnotationService.delete_annotation(db, record_id, current_user)
    return MessageResponse(message="标注记录已删除")


@router.get("/list", response_model=dict)
def get_all_annotations(
    skip: int = 0,
    limit: int = 100,
    search: str = "",
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取所有标注列表（仅管理员）

    权限: 仅管理员
    参数:
        - skip: 跳过的记录数（用于分页）
        - limit: 返回的最大记录数
        - search: 搜索条件（标注员名字或数据标题）

    返回: 标注列表及总数
    """
    # 检查权限：只有管理员才能查看所有标注
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="只有管理员才能查看所有标注"
        )

    # 构建查询
    query = db.query(AnnotationRecord).order_by(
        AnnotationRecord.created_at.desc()
    )

    # 应用搜索条件
    if search:
        from sqlalchemy import or_
        query = query.filter(
            or_(
                AnnotationRecord.annotator_id.in_(
                    db.query(User.id).filter(
                        User.real_name.contains(search)
                    )
                ),
                SourceData.title.contains(search)
            )
        ).join(SourceData)

    # 获取总数
    total = query.count()

    # 获取分页数据
    records = query.offset(skip).limit(limit).all()

    # 构建响应
    history = []
    for record in records:
        source_data = db.query(SourceData).filter(
            SourceData.id == record.source_data_id
        ).first()

        annotator = db.query(User).filter(
            User.id == record.annotator_id
        ).first()

        history.append({
            "id": record.id,
            "record_id": record.id,
            "source_data_id": record.source_data_id,
            "title": source_data.title if source_data else "未知",
            "status": record.status,
            "annotator_id": record.annotator_id,
            "annotator_name": annotator.real_name if annotator else "未知",
            "created_at": record.created_at.isoformat(),
            "submitted_at": record.submitted_at.isoformat() if record.submitted_at else None,
            "revision_count": record.revision_count
        })

    return {
        "history": history,
        "total": total
    }


@router.get("/pdf/{source_id}")
def get_pdf(
    source_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取标注数据的PDF文件

    权限: 已认证用户
    参数:
        - source_id: 源数据ID

    返回: PDF文件（二进制内容）
    """
    log_info(f"用户请求PDF文件", user_id=current_user.id, source_id=source_id)

    # 获取源数据
    source_data = db.query(SourceData).filter(
        SourceData.id == source_id
    ).first()

    if not source_data:
        log_info(f"PDF文件不存在: 数据记录不存在", user_id=current_user.id, source_id=source_id)
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="数据不存在"
        )

    # 检查是否有PDF文件路径
    if not source_data.pdf_path:
        log_info(f"数据没有关联PDF", user_id=current_user.id, source_id=source_id)
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="该数据没有关联的PDF文件"
        )

    # 构建完整的文件路径
    pdf_full_path = FileService.get_pdf_full_path(source_data.pdf_path)

    # 检查文件是否存在
    if not pdf_full_path.exists():
        log_file_operation("GET_PDF", str(pdf_full_path), False, user_id=current_user.id, reason="文件不存在")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="PDF文件不存在"
        )

    # 返回PDF文件
    log_file_operation("GET_PDF", str(pdf_full_path), True, user_id=current_user.id)
    return FileResponse(
        path=pdf_full_path,
        media_type="application/pdf",
        filename=f"{source_data.filename}.pdf"
    )
