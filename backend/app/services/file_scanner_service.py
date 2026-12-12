"""
文件扫描服务 - 定时扫描JSON文件目录，自动导入新文件到数据库
"""
import os
import json
import hashlib
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import and_
import logging

from app.models.source_data import SourceData, DataStatus
from app.services.file_service import FileService

logger = logging.getLogger(__name__)


class FileScanner:
    """文件扫描器 - 自动检测和导入新JSON文件"""

    # 记录已扫描文件的哈希值，避免重复导入
    _scanned_files: Dict[str, str] = {}

    @staticmethod
    def compute_file_hash(file_path: Path) -> str:
        """计算文件的MD5哈希值"""
        try:
            md5_hash = hashlib.md5()
            with open(file_path, "rb") as f:
                for chunk in iter(lambda: f.read(8192), b""):
                    md5_hash.update(chunk)
            return md5_hash.hexdigest()
        except Exception as e:
            logger.error(f"计算文件哈希失败: {file_path}, 错误: {e}")
            return ""

    @staticmethod
    def is_valid_json(file_path: Path) -> bool:
        """检查文件是否是有效的JSON"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                json.load(f)
            return True
        except (json.JSONDecodeError, UnicodeDecodeError) as e:
            logger.warning(f"无效的JSON文件: {file_path}, 错误: {e}")
            return False
        except Exception as e:
            logger.error(f"检查JSON文件失败: {file_path}, 错误: {e}")
            return False

    @staticmethod
    def file_exists_in_db(db: Session, file_path: str) -> bool:
        """检查文件是否已在数据库中"""
        existing = db.query(SourceData).filter(
            SourceData.file_path == file_path
        ).first()
        return existing is not None

    @staticmethod
    def scan_directory(db: Session, directory: Optional[Path] = None) -> Dict[str, Any]:
        """
        扫描目录中的JSON文件并导入到数据库
        支持两种结构:
        1. 平面结构: directory/*.json
        2. 子目录结构: directory/subdir/data.json (with optional reference.pdf)

        Args:
            db: 数据库会话
            directory: 扫描的目录路径，默认为配置的json_files目录

        Returns:
            扫描结果，包含新导入的文件数、跳过的文件数等信息
        """
        if directory is None:
            directory = FileService.JSON_DIR

        result = {
            "timestamp": datetime.utcnow().isoformat(),
            "directory": str(directory),
            "total_files": 0,
            "new_files": 0,
            "skipped_files": 0,
            "imported_files": [],
            "skipped_files_list": [],
            "errors": []
        }

        # 确保目录存在
        if not directory.exists():
            logger.warning(f"目录不存在: {directory}")
            result["errors"].append(f"目录不存在: {directory}")
            return result

        try:
            # 同时支持平面结构和子目录结构
            json_files = []

            # 1. 扫描平面结构：当前目录下的JSON文件
            json_files.extend(list(directory.glob("*.json")))

            # 2. 扫描子目录结构：子目录下的data.json文件
            for subdir in directory.iterdir():
                if subdir.is_dir():
                    data_json = subdir / "data.json"
                    if data_json.exists():
                        json_files.append(data_json)

            result["total_files"] = len(json_files)
            logger.info(f"开始扫描目录: {directory}, 找到 {len(json_files)} 个JSON文件")

            for json_file in json_files:
                try:
                    file_name = json_file.name
                    relative_path = str(json_file.relative_to(directory))

                    # 检查文件是否已在数据库中
                    if FileScanner.file_exists_in_db(db, relative_path):
                        logger.debug(f"文件已存在于数据库: {relative_path}")
                        result["skipped_files"] += 1
                        result["skipped_files_list"].append({
                            "filename": relative_path,
                            "reason": "已存在于数据库"
                        })
                        continue

                    # 计算文件哈希
                    file_hash = FileScanner.compute_file_hash(json_file)

                    # 检查是否是有效的JSON
                    if not FileScanner.is_valid_json(json_file):
                        logger.warning(f"跳过无效的JSON文件: {relative_path}")
                        result["skipped_files"] += 1
                        result["skipped_files_list"].append({
                            "filename": relative_path,
                            "reason": "无效的JSON格式"
                        })
                        continue

                    # 加载JSON数据
                    with open(json_file, 'r', encoding='utf-8') as f:
                        json_data = json.load(f)

                    # 提取标题
                    title = FileService.extract_title_from_json(json_data)

                    # 检查是否存在对应的PDF文件（仅对子目录结构）
                    pdf_path = None
                    if json_file.parent != directory:  # 这是子目录中的文件
                        pdf_file = json_file.parent / "reference.pdf"
                        if pdf_file.exists():
                            pdf_path = str(pdf_file.relative_to(directory))

                    # 创建源数据记录
                    source_data = SourceData(
                        filename=json_file.parent.name if json_file.parent != directory else file_name,
                        file_path=relative_path,
                        pdf_path=pdf_path,
                        title=title,
                        status=DataStatus.PENDING,
                        created_by=None  # 文件扫描自动导入，没有特定的创建者
                    )

                    db.add(source_data)
                    db.commit()
                    db.refresh(source_data)

                    logger.info(f"成功导入文件: {relative_path} (ID: {source_data.id}, 标题: {title}, PDF: {pdf_path})")

                    result["new_files"] += 1
                    result["imported_files"].append({
                        "id": source_data.id,
                        "filename": source_data.filename,
                        "title": title,
                        "status": source_data.status.value,
                        "pdf_path": pdf_path
                    })

                    # 记录文件哈希
                    FileScanner._scanned_files[str(json_file)] = file_hash

                except Exception as e:
                    logger.error(f"处理文件失败: {relative_path}, 错误: {e}")
                    result["skipped_files"] += 1
                    result["errors"].append(f"处理文件 {relative_path} 失败: {str(e)}")

        except Exception as e:
            logger.error(f"扫描目录失败: {directory}, 错误: {e}")
            result["errors"].append(f"扫描目录失败: {str(e)}")

        logger.info(f"扫描完成: 新导入 {result['new_files']} 个文件, 跳过 {result['skipped_files']} 个文件")

        return result

    @staticmethod
    def scan_subdirectories(db: Session, root_directory: Optional[Path] = None) -> Dict[str, Any]:
        """
        递归扫描目录及其子目录中的JSON文件

        Args:
            db: 数据库会话
            root_directory: 根目录路径

        Returns:
            扫描结果汇总
        """
        if root_directory is None:
            root_directory = FileService.JSON_DIR

        overall_result = {
            "timestamp": datetime.utcnow().isoformat(),
            "root_directory": str(root_directory),
            "total_new_files": 0,
            "total_skipped_files": 0,
            "directories": [],
            "all_errors": []
        }

        try:
            # 扫描根目录
            root_result = FileScanner.scan_directory(db, root_directory)
            overall_result["directories"].append(root_result)
            overall_result["total_new_files"] += root_result["new_files"]
            overall_result["total_skipped_files"] += root_result["skipped_files"]

            # 扫描所有子目录
            for subdirectory in root_directory.iterdir():
                if subdirectory.is_dir():
                    sub_result = FileScanner.scan_directory(db, subdirectory)
                    overall_result["directories"].append(sub_result)
                    overall_result["total_new_files"] += sub_result["new_files"]
                    overall_result["total_skipped_files"] += sub_result["skipped_files"]

                    if sub_result["errors"]:
                        overall_result["all_errors"].extend(sub_result["errors"])

        except Exception as e:
            logger.error(f"递归扫描失败: {e}")
            overall_result["all_errors"].append(f"递归扫描失败: {str(e)}")

        return overall_result

    @staticmethod
    def get_pending_count(db: Session) -> int:
        """获取待标注的数据数量"""
        count = db.query(SourceData).filter(
            SourceData.status == DataStatus.PENDING
        ).count()
        return count

    @staticmethod
    def get_all_source_data(db: Session, skip: int = 0, limit: int = 100) -> tuple[List[Dict[str, Any]], int]:
        """获取所有源数据列表"""
        query = db.query(SourceData).order_by(SourceData.created_at.desc())
        total = query.count()
        records = query.offset(skip).limit(limit).all()

        data_list = []
        for record in records:
            data_list.append({
                "id": record.id,
                "filename": record.filename,
                "title": record.title,
                "status": record.status.value,
                "created_at": record.created_at.isoformat(),
                "updated_at": record.updated_at.isoformat()
            })

        return data_list, total
