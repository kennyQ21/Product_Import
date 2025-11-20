"""
Pydantic schemas for Product API
"""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, validator


class ProductBase(BaseModel):
    sku: str = Field(..., min_length=1, max_length=255, description="Product SKU (case-insensitive)")
    name: str = Field(..., min_length=1, max_length=500, description="Product name")
    description: Optional[str] = Field(None, description="Product description")
    is_active: bool = Field(True, description="Whether the product is active")

    @validator('sku')
    def sku_to_lowercase(cls, v):
        """Convert SKU to lowercase for case-insensitive storage"""
        return v.lower().strip() if v else v


class ProductCreate(ProductBase):
    pass


class ProductUpdate(BaseModel):
    sku: Optional[str] = Field(None, min_length=1, max_length=255)
    name: Optional[str] = Field(None, min_length=1, max_length=500)
    description: Optional[str] = None
    is_active: Optional[bool] = None

    @validator('sku')
    def sku_to_lowercase(cls, v):
        """Convert SKU to lowercase for case-insensitive storage"""
        return v.lower().strip() if v else v


class Product(ProductBase):
    id: int
    created_at: Optional[datetime]
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True


class ProductList(BaseModel):
    items: list[Product]
    total: int
    page: int
    page_size: int
    total_pages: int
