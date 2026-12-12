from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from app.models.annotation import AnnotationStatus


class AnnotationDataRequest(BaseModel):
    """标注数据请求"""
    annotated_data: Dict[str, Any]
    annotations: Optional[Dict[str, Any]] = None


class AnnotationSubmitRequest(BaseModel):
    """标注提交请求"""
    action: str = Field(..., pattern="^(passed|rejected|pending)$")


class AnnotationHistoryItem(BaseModel):
    """标注历史项"""
    record_id: int
    source_data_id: int
    title: str
    status: AnnotationStatus
    created_at: str
    submitted_at: Optional[str]
    revision_count: int

    class Config:
        from_attributes = True


class AnnotationDetailResponse(BaseModel):
    """标注详情响应"""
    record_id: int
    source_data_id: int
    title: str
    original_data: Dict[str, Any]
    annotated_data: Dict[str, Any]
    annotations: Optional[Dict[str, Any]]
    status: AnnotationStatus
    revision_count: int
    pdf_url: Optional[str]
    annotator_name: Optional[str] = None
    created_at: Optional[str] = None
    submitted_at: Optional[str] = None


class NextTaskResponse(BaseModel):
    """下一个任务响应"""
    source_data_id: int
    title: str
    json_data: Dict[str, Any]
    pdf_url: Optional[str]
    record_id: Optional[int] = None
    is_revision: bool = False


class AnnotationRecordResponse(BaseModel):
    """标注记录响应"""
    id: int
    status: AnnotationStatus
    revision_count: int
    submitted_at: Optional[str]

    class Config:
        from_attributes = True
