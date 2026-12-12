"""数据库初始化脚本 - 用于创建数据库和表"""
import sys
from pathlib import Path

import pymysql
from sqlalchemy.engine import make_url

sys.path.insert(0, str(Path(__file__).parent))

from app.config import settings
from app.database import init_db, SessionLocal
from app.services.init_service import init_demo_data

# Windows 控制台默认 GBK，重设为 UTF-8 以正常输出符号
if sys.platform == 'win32':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except Exception:
        pass

# 数据库连接信息（从 .env 的 DATABASE_URL 解析，避免硬编码）
_db_url = make_url(settings.DATABASE_URL)
DB_HOST = _db_url.host or "127.0.0.1"
DB_USER = _db_url.username or "root"
DB_PASSWORD = _db_url.password or ""
DB_PORT = _db_url.port or 3306
DB_NAME = _db_url.database or "label_system"


def create_database():
    """创建数据库"""
    try:
        # 连接到 MySQL 服务器
        conn = pymysql.connect(
            host=DB_HOST,
            port=DB_PORT,
            user=DB_USER,
            password=DB_PASSWORD,
            charset='utf8mb4'
        )
        cursor = conn.cursor()

        # 创建数据库
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_NAME} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        print(f"✓ 数据库 '{DB_NAME}' 创建成功或已存在")

        cursor.close()
        conn.close()
    except Exception as e:
        print(f"✗ 创建数据库失败: {e}")
        raise


def init_tables():
    """初始化表"""
    try:
        init_db()
        print("✓ 数据表创建成功")
    except Exception as e:
        print(f"✗ 创建数据表失败: {e}")
        raise


def init_demo_data_func():
    """初始化演示数据"""
    try:
        db = SessionLocal()
        try:
            init_demo_data(db)
            print("✓ 演示数据初始化成功")
        finally:
            db.close()
    except Exception as e:
        print(f"✗ 初始化演示数据失败: {e}")
        raise


if __name__ == "__main__":
    print("开始初始化数据库...")
    print(f"数据库主机: {DB_HOST}")
    print(f"数据库名: {DB_NAME}")
    print()

    try:
        print("1. 创建数据库...")
        create_database()

        print("\n2. 创建数据表...")
        init_tables()

        print("\n3. 初始化演示数据...")
        init_demo_data_func()

        print("\n✓ 数据库初始化完成！")
        print("\n默认账户:")
        print(f"  管理员: {settings.INIT_ADMIN_USERNAME}（密码见 .env 的 INIT_ADMIN_PASSWORD）")
        print("  标注员: annotator1-3（密码见 .env 的 INIT_ANNOTATOR_PASSWORD）")
    except Exception as e:
        print(f"\n✗ 初始化失败: {e}")
        exit(1)
