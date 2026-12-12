from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from app.database import get_db
from app.utils.decorators import require_admin, get_current_user
from app.models.user import User
from app.services.file_service import FileService
from app.config import settings
import json
from pathlib import Path


router = APIRouter(prefix="/api/file", tags=["file"])


@router.post("/upload-json")
def upload_json_file(
    file: UploadFile = File(...),
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """上传JSON文件"""
    try:
        content = file.file.read()
        json_data = json.loads(content)

        # 生成文件路径
        filename = Path(file.filename or "upload.json").name
        file_path = filename

        # 保存JSON文件
        FileService.save_json_file(file_path, json_data)

        # 创建源数据记录
        source_data = FileService.create_source_data(
            db,
            filename,
            file_path,
            created_by=admin_user.id
        )

        return {
            "source_data_id": source_data.id,
            "filename": source_data.filename,
            "title": source_data.title,
            "message": "文件上传成功"
        }

    except json.JSONDecodeError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="JSON格式错误"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"上传失败: {str(e)}"
        )


@router.post("/upload-pdf/{source_data_id}")
def upload_pdf_file(
    source_data_id: int,
    file: UploadFile = File(...),
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """上传PDF文件"""
    try:
        # 获取源数据
        source_data = FileService.get_source_data(db, source_data_id)

        # 保存PDF文件
        FileService._ensure_dirs()
        pdf_filename = f"source_{source_data_id}.pdf"
        pdf_path = FileService.PDF_DIR / pdf_filename

        with open(pdf_path, "wb") as f:
            f.write(file.file.read())

        # 更新源数据PDF路径
        source_data.pdf_path = str(pdf_path.relative_to(settings.data_path))
        db.add(source_data)
        db.commit()

        return {
            "source_data_id": source_data.id,
            "pdf_path": source_data.pdf_path,
            "message": "PDF上传成功"
        }

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"上传失败: {str(e)}"
        )


@router.get("/download/{source_data_id}")
def download_json_file(
    source_data_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """下载JSON文件（标注数据导出）"""
    source_data = FileService.get_source_data(db, source_data_id)
    file_path = FileService.JSON_DIR / source_data.file_path

    if not file_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="文件不存在"
        )

    return FileResponse(
        path=file_path,
        filename=source_data.filename,
        media_type="application/json"
    )
