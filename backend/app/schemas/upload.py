"""
Pydantic schemas for upload and task status
"""
from typing import Optional, Any
from pydantic import BaseModel


class UploadResponse(BaseModel):
    task_id: str
    message: str
    status: str


class TaskStatus(BaseModel):
    task_id: str
    status: str  # 'PENDING', 'PROCESSING', 'SUCCESS', 'FAILURE'
    progress: Optional[int] = None  # Percentage (0-100)
    current: Optional[int] = None  # Current row being processed
    total: Optional[int] = None  # Total rows
    message: Optional[str] = None
    result: Optional[Any] = None
    error: Optional[str] = None
