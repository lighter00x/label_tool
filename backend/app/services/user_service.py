"""用户管理服务"""
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.models.user import User, UserRole
from app.models.annotation import AnnotationStatistics, AnnotationRecord
from app.utils.security import hash_password, generate_temp_password
from fastapi import HTTPException, status


class UserService:
    """用户服务类 - 处理所有用户相关的业务逻辑"""

    @staticmethod
    def create_user(
        db: Session,
        username: str,
        real_name: str,
        role: UserRole = UserRole.ANNOTATOR
    ) -> tuple:
        """
        创建用户（管理员使用，自动生成临时密码）

        Args:
            db: 数据库会话
            username: 用户名
            real_name: 真实姓名
            role: 用户角色（默认为标注员）

        Returns:
            (user, temp_password) 元组
        """
        # 检查用户名是否已存在
        existing = db.query(User).filter(User.username == username).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="用户名已存在"
            )

        # 生成临时密码
        temp_password = generate_temp_password()

        # 创建新用户
        user = User(
            username=username,
            password_hash=hash_password(temp_password),
            real_name=real_name,
            role=role,
            is_active=True
        )

        db.add(user)
        db.flush()  # 获取用户ID

        # 如果是标注员，自动创建统计记录
        if role == UserRole.ANNOTATOR:
            statistics = AnnotationStatistics(annotator_id=user.id)
            db.add(statistics)

        db.commit()
        db.refresh(user)

        return user, temp_password

    @staticmethod
    def get_user_by_id(db: Session, user_id: int) -> User:
        """获取用户信息"""
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="用户不存在"
            )
        return user

    @staticmethod
    def get_all_users(db: Session, skip: int = 0, limit: int = 100):
        """
        获取所有用户列表（分页）

        Returns:
            {"users": [...], "total": int}
        """
        users = db.query(User).offset(skip).limit(limit).all()
        total = db.query(func.count(User.id)).scalar()
        return {"users": users, "total": total}

    @staticmethod
    def update_user_password(db: Session, user_id: int, new_password: str) -> User:
        """更新用户密码（管理员操作）"""
        user = UserService.get_user_by_id(db, user_id)
        user.password_hash = hash_password(new_password)
        db.add(user)
        db.commit()
        db.refresh(user)
        return user

    @staticmethod
    def update_user_status(db: Session, user_id: int, is_active: bool) -> User:
        """更新用户激活状态"""
        user = UserService.get_user_by_id(db, user_id)
        user.is_active = is_active
        db.add(user)
        db.commit()
        db.refresh(user)
        return user

    @staticmethod
    def delete_user(db: Session, user_id: int) -> bool:
        """
        删除用户（包括相关的统计信息）
        """
        user = UserService.get_user_by_id(db, user_id)

        # 存在标注记录的用户不允许直接删除，避免数据丢失和外键错误
        record_count = db.query(AnnotationRecord).filter(
            AnnotationRecord.annotator_id == user_id
        ).count()
        if record_count > 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"该用户存在 {record_count} 条标注记录，无法删除"
            )

        # 删除相关的统计信息
        db.query(AnnotationStatistics).filter(
            AnnotationStatistics.annotator_id == user_id
        ).delete()

        db.delete(user)
        db.commit()
        return True

    @staticmethod
    def update_user_profile(db: Session, user_id: int, real_name: str) -> User:
        """更新用户资料"""
        user = UserService.get_user_by_id(db, user_id)
        user.real_name = real_name
        db.add(user)
        db.commit()
        db.refresh(user)
        return user

    @staticmethod
    def get_user_statistics(db: Session, user_id: int) -> dict:
        """获取用户标注统计（按标注记录实时汇总）"""
        rows = db.query(
            AnnotationRecord.status,
            func.count(AnnotationRecord.id)
        ).filter(
            AnnotationRecord.annotator_id == user_id
        ).group_by(AnnotationRecord.status).all()

        counts = {}
        for record_status, count in rows:
            key = record_status.value if hasattr(record_status, "value") else str(record_status)
            counts[key] = count

        passed = counts.get("passed", 0)
        rejected = counts.get("rejected", 0)
        revised_passed = counts.get("revised_passed", 0)

        return {
            "total_annotated": passed + rejected + revised_passed,
            "passed": passed,
            "rejected": rejected,
            "revised_passed": revised_passed
        }
