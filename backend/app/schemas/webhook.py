"""
Pydantic schemas for Webhook API
"""
from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field, HttpUrl


class WebhookBase(BaseModel):
    url: str = Field(..., description="Webhook URL")
    event_type: str = Field(..., description="Event type (e.g., product.created, product.updated, product.deleted)")
    is_active: bool = Field(True, description="Whether the webhook is active")
    description: Optional[str] = Field(None, max_length=500, description="Webhook description")
    headers: Optional[Dict[str, str]] = Field(None, description="Custom headers to include in webhook requests")


class WebhookCreate(WebhookBase):
    pass


class WebhookUpdate(BaseModel):
    url: Optional[str] = None
    event_type: Optional[str] = None
    is_active: Optional[bool] = None
    description: Optional[str] = None
    headers: Optional[Dict[str, str]] = None


class Webhook(WebhookBase):
    id: int
    created_at: Optional[datetime]
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True


class WebhookTest(BaseModel):
    status_code: int
    response_time: float
    success: bool
    message: str
