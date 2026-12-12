"""初始化服务 - 创建演示数据和加载文件数据"""
from sqlalchemy.orm import Session
from app.config import settings
from app.models.user import User, UserRole
from app.models.annotation import AnnotationStatistics
from app.utils.security import hash_password
from app.services.file_service import FileService


def init_demo_data(db: Session):
    """初始化演示数据"""

    # 检查是否已初始化
    if db.query(User).filter(User.username == settings.INIT_ADMIN_USERNAME).first():
        return  # 已初始化，直接返回

    # 创建管理员账户
    admin = User(
        username=settings.INIT_ADMIN_USERNAME,
        password_hash=hash_password(settings.INIT_ADMIN_PASSWORD),
        real_name="系统管理员",
        role=UserRole.ADMIN,
        is_active=True
    )
    db.add(admin)
    db.flush()  # 获取管理员ID

    # 创建标注员账户
    annotators_data = [
        {"username": "annotator1", "password": settings.INIT_ANNOTATOR_PASSWORD, "real_name": "标注员1"},
        {"username": "annotator2", "password": settings.INIT_ANNOTATOR_PASSWORD, "real_name": "标注员2"},
        {"username": "annotator3", "password": settings.INIT_ANNOTATOR_PASSWORD, "real_name": "标注员3"},
    ]

    annotator_ids = []
    for data in annotators_data:
        annotator = User(
            username=data["username"],
            password_hash=hash_password(data["password"]),
            real_name=data["real_name"],
            role=UserRole.ANNOTATOR,
            is_active=True
        )
        db.add(annotator)
        db.flush()
        annotator_ids.append(annotator.id)

        # 为每个标注员创建统计记录
        stats = AnnotationStatistics(
            annotator_id=annotator.id,
            total_annotated=0,
            passed=0,
            rejected=0,
            revised_passed=0
        )
        db.add(stats)

    db.commit()


def init_source_data(db: Session):
    """
    初始化源数据 - 扫描子目录结构加载数据文件

    期望的目录结构:
    backend/data/json_files/
      ├─ dataset_1/
      │  ├─ data.json
      │  └─ reference.pdf
      └─ dataset_2/
         ├─ data.json
         └─ reference.pdf
    """
    try:
        count = FileService.scan_json_files_in_subdirs(db)
        if count > 0:
            print(f"✓ 成功加载 {count} 个源数据文件")
        else:
            print("✓ 源数据初始化完成（未找到新文件或所有文件已存在）")
    except Exception as e:
        print(f"Warning: 源数据初始化失败: {e}")
        pass
