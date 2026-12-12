"""通用数据模式"""
from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class TimeStampSchema(BaseModel):
    """带时间戳的基础Schema"""
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class MessageResponse(BaseModel):
    """通用消息响应"""
    message: str
