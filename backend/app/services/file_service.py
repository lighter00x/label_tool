"""文件处理服务"""
import json
from pathlib import Path
from typing import Dict, Any, Optional

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.config import settings
from app.models.source_data import SourceData, DataStatus


class FileService:
    """文件处理服务 - 处理 JSON 和 PDF 文件"""

    # 数据目录配置（统一由配置文件提供，支持环境变量覆盖）
    JSON_DIR = settings.json_files_path
    PDF_DIR = settings.upload_path

    @staticmethod
    def _ensure_dirs():
        """确保数据目录存在"""
        FileService.JSON_DIR.mkdir(parents=True, exist_ok=True)
        FileService.PDF_DIR.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def get_pdf_full_path(pdf_path: str) -> Path:
        """
        解析PDF文件的实际路径

        扫描导入的PDF路径相对于 data/json_files 目录，
        上传的PDF路径相对于 data 目录，这里做兼容处理。
        """
        candidate = FileService.JSON_DIR / pdf_path
        if candidate.exists():
            return candidate

        upload_candidate = settings.data_path / pdf_path
        if upload_candidate.exists():
            return upload_candidate

        return candidate

    @staticmethod
    def load_json_file(file_path: str) -> Dict[str, Any]:
        """
        加载JSON文件

        Args:
            file_path: 相对于 JSON_DIR 的文件路径

        Returns:
            解析后的 JSON 数据

        Raises:
            HTTPException: 文件不存在或格式错误
        """
        full_path = FileService.JSON_DIR / file_path

        if not full_path.exists():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="文件不存在"
            )

        try:
            with open(full_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except json.JSONDecodeError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="JSON文件格式错误"
            )

    @staticmethod
    def save_json_file(file_path: str, data: Dict[str, Any]) -> bool:
        """
        保存JSON文件

        Args:
            file_path: 相对于 JSON_DIR 的文件路径
            data: 要保存的数据

        Returns:
            True 如果保存成功
        """
        FileService._ensure_dirs()
        full_path = FileService.JSON_DIR / file_path

        # 确保目录存在
        full_path.parent.mkdir(parents=True, exist_ok=True)

        try:
            with open(full_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            return True
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"文件保存失败: {str(e)}"
            )

    @staticmethod
    def extract_title_from_json(data: Dict[str, Any]) -> Optional[str]:
        """
        从JSON数据中提取标题

        Args:
            data: JSON 数据

        Returns:
            提取的标题，如果无法提取则返回 "未命名"
        """
        try:
            return data.get("基本信息", {}).get("论文题目", "未命名")
        except:
            return "未命名"

    @staticmethod
    def create_source_data(
        db: Session,
        filename: str,
        file_path: str,
        pdf_path: Optional[str] = None,
        created_by: Optional[int] = None
    ) -> SourceData:
        """
        创建源数据记录

        Args:
            db: 数据库会话
            filename: 文件名
            file_path: JSON 文件路径
            pdf_path: PDF 文件路径（可选）
            created_by: 创建者 ID（可选）

        Returns:
            创建的 SourceData 对象
        """
        # 检查文件是否存在
        json_data = FileService.load_json_file(file_path)

        # 提取标题
        title = FileService.extract_title_from_json(json_data)

        # 创建记录
        source_data = SourceData(
            filename=filename,
            file_path=file_path,
            pdf_path=pdf_path,
            title=title,
            status=DataStatus.PENDING,
            created_by=created_by
        )

        db.add(source_data)
        db.commit()
        db.refresh(source_data)

        return source_data

    @staticmethod
    def get_source_data(db: Session, source_id: int) -> SourceData:
        """获取源数据"""
        source_data = db.query(SourceData).filter(
            SourceData.id == source_id
        ).first()

        if not source_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="数据不存在"
            )

        return source_data

    @staticmethod
    def get_pending_data(db: Session, limit: int = 1):
        """获取待标注数据"""
        data = db.query(SourceData).filter(
            SourceData.status == DataStatus.PENDING
        ).limit(limit).all()

        return data

    @staticmethod
    def update_data_status(
        db: Session,
        source_id: int,
        status: DataStatus
    ) -> SourceData:
        """更新数据状态"""
        source_data = FileService.get_source_data(db, source_id)
        source_data.status = status
        db.add(source_data)
        db.commit()
        db.refresh(source_data)
        return source_data

    @staticmethod
    def scan_json_files_in_subdirs(db: Session, created_by: Optional[int] = None) -> int:
        """
        递归扫描子目录中的JSON和PDF文件

        期望目录结构:
        data/json_files/
          ├─ dataset_1/
          │  ├─ data.json
          │  └─ reference.pdf
          └─ dataset_2/
             ├─ data.json
             └─ reference.pdf

        Args:
            db: 数据库会话
            created_by: 创建者 ID（可选）

        Returns:
            新增的源数据数量
        """
        FileService._ensure_dirs()

        count = 0
        json_dir = FileService.JSON_DIR

        # 遍历JSON目录的所有子目录
        for subdir in json_dir.iterdir():
            if not subdir.is_dir():
                continue

            # 寻找 data.json 文件
            data_json_path = subdir / "data.json"
            if not data_json_path.exists():
                continue

            # 寻找 reference.pdf 文件（可选）
            pdf_path = subdir / "reference.pdf"
            pdf_relative_path = None

            if pdf_path.exists():
                pdf_relative_path = str(pdf_path.relative_to(json_dir))

            # 检查是否已存在
            json_relative_path = str(data_json_path.relative_to(json_dir))
            existing = db.query(SourceData).filter(
                SourceData.file_path == json_relative_path
            ).first()

            if existing:
                continue  # 跳过已存在的记录

            try:
                # 创建源数据记录
                FileService.create_source_data(
                    db,
                    filename=subdir.name,
                    file_path=json_relative_path,
                    pdf_path=pdf_relative_path,
                    created_by=created_by
                )
                count += 1
            except Exception as e:
                # 记录错误但继续处理其他目录
                print(f"Failed to create source data for {subdir.name}: {str(e)}")
                continue

        return count
