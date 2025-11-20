"""
Product model with case-insensitive SKU
"""
from sqlalchemy import Column, Integer, String, Boolean, Text, DateTime, Index
from sqlalchemy.sql import func
from app.database import Base


class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    sku = Column(String(255), unique=True, nullable=False, index=True)
    name = Column(String(500), nullable=False)
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Create a functional index for case-insensitive SKU lookups
    __table_args__ = (
        Index('idx_sku_lower', func.lower(sku), unique=True),
    )

    def __repr__(self):
        return f"<Product(sku={self.sku}, name={self.name}, is_active={self.is_active})>"
