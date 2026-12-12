"""
文件扫描管理API - 提供手动触发和管理文件扫描功能
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.utils.decorators import require_admin
from app.models.user import User
from app.services.file_scanner_service import FileScanner
from app.services.background_tasks import immediate_scan

router = APIRouter(prefix="/api/scanner", tags=["scanner"])


@router.post("/scan")
def trigger_scan(
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    立即触发一次文件扫描

    权限: 仅管理员
    返回: 扫描结果，包括新导入的文件列表

    示例:
        curl -X POST http://localhost:8000/api/scanner/scan \\
          -H "Authorization: Bearer <TOKEN>"
    """
    # 使用新的子目录扫描方法
    from app.services.file_service import FileService

    count = FileService.scan_json_files_in_subdirs(db, admin_user.id)

    return {
        "message": "文件扫描完成",
        "count": count
    }


@router.get("/pending-count")
def get_pending_count(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    获取待标注数据的数量

    权限: 仅管理员
    返回: 待标注数据的数量

    示例:
        curl -X GET http://localhost:8000/api/scanner/pending-count \\
          -H "Authorization: Bearer <TOKEN>"
    """
    pending_count = FileScanner.get_pending_count(db)

    return {
        "pending_count": pending_count,
        "message": f"当前有 {pending_count} 项待标注数据"
    }


@router.get("/source-data-list")
def get_source_data_list(
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    获取所有源数据列表

    权限: 仅管理员
    参数:
        - skip: 跳过的记录数（用于分页）
        - limit: 返回的最大记录数

    返回: 源数据列表及总数

    示例:
        curl -X GET "http://localhost:8000/api/scanner/source-data-list?skip=0&limit=20" \\
          -H "Authorization: Bearer <TOKEN>"
    """
    data_list, total = FileScanner.get_all_source_data(db, skip, limit)

    return {
        "total": total,
        "skip": skip,
        "limit": limit,
        "data": data_list
    }


@router.get("/list")
def get_source_data_list_v2(
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    获取所有源数据列表（前端UI版本）

    权限: 仅管理员
    参数:
        - skip: 跳过的记录数（用于分页）
        - limit: 返回的最大记录数

    返回: 源数据列表及总数
    """
    data_list, total = FileScanner.get_all_source_data(db, skip, limit)

    return {
        "total": total,
        "data": data_list
    }


@router.delete("/delete/{source_id}")
def delete_source_data(
    source_id: int,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    删除源数据（管理员）

    权限: 仅管理员
    参数:
        - source_id: 源数据ID

    返回: 删除结果消息
    """
    from app.models.source_data import SourceData
    from app.models.annotation import AnnotationRecord

    source_data = db.query(SourceData).filter(
        SourceData.id == source_id
    ).first()

    if not source_data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="数据不存在"
        )

    record_count = db.query(AnnotationRecord).filter(
        AnnotationRecord.source_data_id == source_id
    ).count()
    if record_count > 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"该数据存在 {record_count} 条标注记录，请先清理标注记录后再删除"
        )

    db.delete(source_data)
    db.commit()

    return {
        "message": "数据删除成功"
    }
