"""
Webhook model for event notifications
"""
from sqlalchemy import Column, Integer, String, Boolean, DateTime, JSON
from sqlalchemy.sql import func
from app.database import Base


class Webhook(Base):
    __tablename__ = "webhooks"

    id = Column(Integer, primary_key=True, index=True)
    url = Column(String(2048), nullable=False)
    event_type = Column(String(100), nullable=False)  # e.g., 'product.created', 'product.updated', 'product.deleted'
    is_active = Column(Boolean, default=True, nullable=False)
    description = Column(String(500), nullable=True)
    headers = Column(JSON, nullable=True)  # Optional custom headers
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    def __repr__(self):
        return f"<Webhook(url={self.url}, event_type={self.event_type}, is_active={self.is_active})>"
