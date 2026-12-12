"""日志工具模块 - 配置和管理应用日志"""
import logging
import logging.handlers
from pathlib import Path
from datetime import datetime
from app.config import settings

# 创建日志目录（路径由配置提供）
LOG_DIR = settings.logs_path
LOG_DIR.mkdir(parents=True, exist_ok=True)

# 日志文件路径
LOG_FILE = LOG_DIR / f"app_{datetime.now().strftime('%Y%m%d')}.log"
ERROR_LOG_FILE = LOG_DIR / f"error_{datetime.now().strftime('%Y%m%d')}.log"


def setup_logger():
    """设置应用日志配置"""

    # 创建主logger
    logger = logging.getLogger("app")
    logger.setLevel(logging.DEBUG if settings.DEBUG else logging.INFO)

    # 清除已有的handlers
    logger.handlers.clear()

    # 日志格式
    formatter = logging.Formatter(
        fmt='%(asctime)s | %(levelname)-8s | %(name)s:%(funcName)s:%(lineno)d | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # 1. 控制台处理器 - 输出到终端
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # 2. 文件处理器 - 输出到日志文件（轮转）
    file_handler = logging.handlers.RotatingFileHandler(
        filename=LOG_FILE,
        maxBytes=10 * 1024 * 1024,  # 10MB
        backupCount=10,
        encoding='utf-8'
    )
    file_handler.setLevel(logging.DEBUG if settings.DEBUG else logging.INFO)
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    # 3. 错误日志处理器 - 仅输出ERROR及以上级别
    error_handler = logging.handlers.RotatingFileHandler(
        filename=ERROR_LOG_FILE,
        maxBytes=10 * 1024 * 1024,  # 10MB
        backupCount=10,
        encoding='utf-8'
    )
    error_handler.setLevel(logging.ERROR)
    error_handler.setFormatter(formatter)
    logger.addHandler(error_handler)

    return logger


# 获取logger实例
logger = setup_logger()


# 常用日志函数
def log_info(message: str, **kwargs):
    """信息日志"""
    if kwargs:
        message = f"{message} | {kwargs}"
    logger.info(message)


def log_debug(message: str, **kwargs):
    """调试日志"""
    if kwargs:
        message = f"{message} | {kwargs}"
    logger.debug(message)


def log_warning(message: str, **kwargs):
    """警告日志"""
    if kwargs:
        message = f"{message} | {kwargs}"
    logger.warning(message)


def log_error(message: str, **kwargs):
    """错误日志"""
    if kwargs:
        message = f"{message} | {kwargs}"
    logger.error(message)


def log_exception(message: str, **kwargs):
    """异常日志"""
    if kwargs:
        message = f"{message} | {kwargs}"
    logger.exception(message)


# 业务日志记录函数
def log_api_request(method: str, path: str, user_id: int = None, status_code: int = None):
    """记录API请求"""
    user_info = f"user_id={user_id}" if user_id else "anonymous"
    status_info = f"status={status_code}" if status_code else ""
    log_info(f"API Request: {method} {path} | {user_info} {status_info}".strip())


def log_authentication(username: str, success: bool, reason: str = None):
    """记录认证事件"""
    if success:
        log_info(f"Authentication Success: username={username}")
    else:
        log_warning(f"Authentication Failed: username={username}, reason={reason}")


def log_annotation_action(action: str, annotator_id: int, source_id: int, record_id: int, **details):
    """记录标注操作"""
    log_info(
        f"Annotation Action: {action}",
        annotator_id=annotator_id,
        source_id=source_id,
        record_id=record_id,
        **details
    )


def log_file_operation(operation: str, file_path: str, success: bool, **details):
    """记录文件操作"""
    status = "success" if success else "failed"
    log_info(
        f"File Operation: {operation} {file_path} [{status}]",
        **details
    )


def log_database_operation(operation: str, table: str, count: int, **details):
    """记录数据库操作"""
    log_debug(
        f"Database Operation: {operation} on {table}",
        affected_rows=count,
        **details
    )
