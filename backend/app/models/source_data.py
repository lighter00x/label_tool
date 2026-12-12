"""源数据模型"""
from sqlalchemy import Column, Integer, String, Enum as SQLEnum, ForeignKey, JSON, Boolean, DateTime
from sqlalchemy.orm import relationship
from app.models.base import Base, TimeStampMixin
from enum import Enum
from datetime import datetime


class DataStatus(str, Enum):
    """数据状态"""
    PENDING = "pending"        # 待标注
    ANNOTATING = "annotating"  # 标注中
    ANNOTATED = "annotated"    # 已标注
    APPROVED = "approved"      # 已通过


class SourceData(Base, TimeStampMixin):
    """源数据模型"""
    __tablename__ = "source_data"

    id = Column(Integer, primary_key=True, index=True)
    # 文件名：最多200字符（包含后缀，足够存储各类文件名）
    filename = Column(String(200), nullable=False)
    # 文件路径：本地路径或服务器路径，设500字符（避免长路径溢出）
    file_path = Column(String(500), nullable=False)  # JSON文件路径
    # PDF路径：同文件路径，设500字符
    pdf_path = Column(String(500), nullable=True)    # PDF文件路径
    # 标题：从JSON提取，最多300字符（足够覆盖大多数标题场景）
    title = Column(String(300), nullable=True)       # 从JSON提取的标题
    # 状态：枚举类型（无需修改）
    status = Column(SQLEnum(DataStatus), default=DataStatus.PENDING, index=True)
    # 外键（无需修改）
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)

    # 数据锁定相关字段（防止并发标注冲突）
    is_locked = Column(Boolean, default=False, index=True)  # 是否被锁定
    locked_by = Column(Integer, ForeignKey("users.id"), nullable=True)  # 锁定者ID
    locked_at = Column(DateTime, nullable=True)  # 锁定时间

    # 关系（无需修改）
    annotation_records = relationship("AnnotationRecord", back_populates="source_data")
    created_by_user = relationship(
        "User",
        back_populates="source_data",
        foreign_keys=[created_by],
        viewonly=True
    )
    locked_by_user = relationship(
        "User",
        foreign_keys=[locked_by],
        viewonly=True
    )