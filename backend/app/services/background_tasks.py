"""
后台定时任务服务 - 使用APScheduler进行定时文件扫描
"""
import logging
import threading
import time
from typing import Optional
from datetime import datetime
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger

from app.database import SessionLocal
from app.services.file_scanner_service import FileScanner

logger = logging.getLogger(__name__)

# 全局调度器实例
_scheduler: Optional[BackgroundScheduler] = None
_scheduler_lock = threading.Lock()


def get_scheduler() -> BackgroundScheduler:
    """获取或创建全局调度器"""
    global _scheduler

    if _scheduler is None:
        with _scheduler_lock:
            if _scheduler is None:
                _scheduler = BackgroundScheduler()
                _scheduler.start()
                logger.info("后台任务调度器已启动")

    return _scheduler


def scan_files_job():
    """
    定时扫描文件的任务
    在后台线程中执行，不会阻塞主线程
    """
    try:
        logger.info(f"[{datetime.utcnow().isoformat()}] 开始文件扫描任务...")

        # 创建新的数据库会话
        db = SessionLocal()

        try:
            # 执行文件扫描
            result = FileScanner.scan_directory(db)

            # 记录扫描结果
            if result["new_files"] > 0:
                logger.info(f"文件扫描完成: 新导入 {result['new_files']} 个文件")
                logger.info(f"导入的文件: {result['imported_files']}")

            if result["skipped_files"] > 0:
                logger.debug(f"跳过了 {result['skipped_files']} 个文件")

            if result["errors"]:
                logger.warning(f"扫描过程中出现错误: {result['errors']}")

            # 获取待标注数量
            pending_count = FileScanner.get_pending_count(db)
            logger.info(f"当前待标注数据: {pending_count} 项")

        finally:
            db.close()

    except Exception as e:
        logger.error(f"文件扫描任务执行失败: {e}", exc_info=True)


def start_background_tasks(scan_interval_seconds: int = 30):
    """
    启动后台定时任务

    Args:
        scan_interval_seconds: 扫描间隔，单位为秒，默认30秒
    """
    scheduler = get_scheduler()

    # 检查是否已添加扫描任务
    existing_job = scheduler.get_job("scan_files_job")
    if existing_job is not None:
        logger.info("文件扫描任务已存在，跳过添加")
        return

    # 添加定时任务
    scheduler.add_job(
        scan_files_job,
        trigger=IntervalTrigger(seconds=scan_interval_seconds),
        id="scan_files_job",
        name="定时扫描JSON文件",
        replace_existing=False,
        max_instances=1  # 确保同时只有一个扫描任务在运行
    )

    logger.info(f"文件扫描任务已添加，扫描间隔: {scan_interval_seconds}秒")


def stop_background_tasks():
    """停止后台定时任务"""
    global _scheduler

    if _scheduler is not None:
        _scheduler.shutdown()
        _scheduler = None
        logger.info("后台任务调度器已停止")


def immediate_scan():
    """
    立即执行一次文件扫描
    用于手动触发扫描，不受定时间隔限制
    """
    try:
        logger.info("立即执行文件扫描...")
        db = SessionLocal()
        try:
            result = FileScanner.scan_directory(db)
            return result
        finally:
            db.close()
    except Exception as e:
        logger.error(f"立即扫描失败: {e}")
        return {
            "error": str(e),
            "imported_files": [],
            "errors": [str(e)]
        }
