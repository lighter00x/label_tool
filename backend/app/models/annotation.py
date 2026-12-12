"""标注记录数据模型"""
from sqlalchemy import Column, Integer, String, Enum as SQLEnum, ForeignKey, JSON, DateTime, Index
from sqlalchemy.orm import relationship
from app.models.base import Base, TimeStampMixin
from enum import Enum
from datetime import datetime


class AnnotationStatus(str, Enum):
    """标注状态"""
    DRAFT = "draft"                # 草稿
    PENDING = "pending"            # 待审核
    PASSED = "passed"              # 直接通过
    REJECTED = "rejected"          # 不通过
    REVISED_PASSED = "revised_passed"  # 修改后通过


class AnnotationRecord(Base, TimeStampMixin):
    """标注记录模型"""
    __tablename__ = "annotation_records"

    id = Column(Integer, primary_key=True, index=True)
    source_data_id = Column(Integer, ForeignKey("source_data.id"), nullable=False, index=True)
    annotator_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)

    # 数据字段
    original_data = Column(JSON, nullable=False)  # 原始数据副本
    annotated_data = Column(JSON, nullable=False)  # 标注后的数据
    status = Column(SQLEnum(AnnotationStatus), default=AnnotationStatus.DRAFT, index=True)
    revision_count = Column(Integer, default=0)   # 修改次数
    annotations = Column(JSON, nullable=True)     # 修改详记 {"field": "old->new"}

    submitted_at = Column(DateTime, nullable=True)  # 提交时间

    # 关系
    source_data = relationship("SourceData", back_populates="annotation_records")
    annotator = relationship("User", back_populates="annotation_records")

    # 复合索引：用户的标注记录查询
    __table_args__ = (
        Index('idx_source_annotator', 'source_data_id', 'annotator_id'),
    )


class AnnotationStatistics(Base, TimeStampMixin):
    """标注统计模型"""
    __tablename__ = "annotation_statistics"

    id = Column(Integer, primary_key=True, index=True)
    annotator_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False, index=True)

    total_annotated = Column(Integer, default=0)
    passed = Column(Integer, default=0)
    rejected = Column(Integer, default=0)
    revised_passed = Column(Integer, default=0)

    # 关系
    annotator = relationship("User", back_populates="statistics")
