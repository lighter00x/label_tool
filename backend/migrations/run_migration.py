#!/usr/bin/env python3
"""
数据库迁移脚本 - 添加数据锁定字段到source_data表
执行日期: 2025-11-19
"""

import sys
import os
from pathlib import Path

# 设置编码
if sys.platform == 'win32':
    os.environ['PYTHONIOENCODING'] = 'utf-8'

# 添加backend目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import text, create_engine
from app.config import settings

def run_migration():
    """执行数据库迁移"""

    print("=" * 60)
    print("Start database migration")
    print("=" * 60)

    # 连接到数据库
    try:
        engine = create_engine(settings.DATABASE_URL)
        db_name = settings.DATABASE_URL.split('@')[1] if '@' in settings.DATABASE_URL else settings.DATABASE_URL
        print(f"[OK] Connected to database: {db_name}")
    except Exception as e:
        print(f"[ERROR] Database connection failed: {e}")
        return False

    # 迁移SQL语句列表
    migrations = [
        {
            "name": "添加 is_locked 字段",
            "sql": "ALTER TABLE source_data ADD COLUMN is_locked BOOLEAN DEFAULT FALSE",
        },
        {
            "name": "添加 locked_by 字段",
            "sql": "ALTER TABLE source_data ADD COLUMN locked_by INT NULL",
        },
        {
            "name": "添加 locked_at 字段",
            "sql": "ALTER TABLE source_data ADD COLUMN locked_at DATETIME NULL",
        },
        {
            "name": "添加 is_locked 索引",
            "sql": "CREATE INDEX idx_is_locked ON source_data(is_locked)",
        },
        {
            "name": "添加 locked_by 索引",
            "sql": "CREATE INDEX idx_locked_by ON source_data(locked_by)",
        },
    ]

    # 执行每个迁移
    success_count = 0
    with engine.connect() as connection:
        for migration in migrations:
            try:
                print(f"\nExecuting: {migration['name']}")
                print(f"SQL: {migration['sql']}")

                connection.execute(text(migration['sql']))
                connection.commit()

                print(f"[OK] Success")
                success_count += 1
            except Exception as e:
                error_msg = str(e)
                # 检查是否是因为列已存在的错误（可以忽略）
                if "already exists" in error_msg or "Duplicate column" in error_msg or "Duplicate key" in error_msg:
                    print(f"[WARN] Column/Index already exists, skipping")
                    success_count += 1
                else:
                    print(f"[ERROR] Failed: {error_msg}")

    print("\n" + "=" * 60)
    print(f"Migration completed: {success_count}/{len(migrations)} successful")
    print("=" * 60)

    return success_count == len(migrations)

if __name__ == "__main__":
    success = run_migration()
    sys.exit(0 if success else 1)
