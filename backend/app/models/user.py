"""用户数据模型"""
from sqlalchemy import Column, Integer, String, Boolean, Enum as SQLEnum
from sqlalchemy.orm import relationship
from app.models.base import Base, TimeStampMixin
from enum import Enum


class UserRole(str, Enum):
    """用户角色"""
    ADMIN = "admin"
    ANNOTATOR = "annotator"


class User(Base, TimeStampMixin):
    """用户模型"""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    # 用户名：最多50字符（支持中英文，50足够）
    username = Column(String(50), unique=True, index=True, nullable=False)
    # 密码哈希：bcrypt/sha256 哈希值固定长度~60，设100冗余避免不够
    password_hash = Column(String(100), nullable=False)
    # 真实姓名：支持中文，最多50字符（姓名一般不超过20字）
    real_name = Column(String(50), nullable=False)
    # 角色：枚举类型（无需改）
    role = Column(SQLEnum(UserRole), default=UserRole.ANNOTATOR)
    # 邮箱：最多100字符（符合邮箱格式的最大长度一般不超过80）
    email = Column(String(100), nullable=True)
    # 账号状态（无需改）
    is_active = Column(Boolean, default=True)

    # 关系（无需改）
    annotation_records = relationship("AnnotationRecord", back_populates="annotator")
    statistics = relationship("AnnotationStatistics", back_populates="annotator", uselist=False)
    # 用户创建的数据
    source_data = relationship(
        "SourceData",
        back_populates="created_by_user",
        foreign_keys="SourceData.created_by"
    )
    # 用户锁定的数据
    locked_source_data = relationship(
        "SourceData",
        foreign_keys="SourceData.locked_by",
        viewonly=True
    )