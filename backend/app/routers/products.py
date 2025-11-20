"""
Product CRUD API endpoints
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_, func
from typing import Optional
from app.database import get_db
from app.models import Product
from app.schemas import product as schemas
from app.tasks import trigger_webhooks

router = APIRouter(prefix="/products", tags=["products"])


@router.get("", response_model=schemas.ProductList)
def list_products(
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(50, ge=1, le=1000, description="Items per page"),
    sku: Optional[str] = Query(None, description="Filter by SKU (case-insensitive)"),
    name: Optional[str] = Query(None, description="Filter by name (partial match)"),
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
    description: Optional[str] = Query(None, description="Filter by description (partial match)"),
    db: Session = Depends(get_db)
):
    """
    Get paginated list of products with optional filters
    """
    query = db.query(Product)
    
    # Apply filters
    if sku:
        query = query.filter(func.lower(Product.sku).contains(sku.lower()))
    
    if name:
        query = query.filter(Product.name.ilike(f"%{name}%"))
    
    if is_active is not None:
        query = query.filter(Product.is_active == is_active)
    
    if description:
        query = query.filter(Product.description.ilike(f"%{description}%"))
    
    # Get total count
    total = query.count()
    
    # Apply pagination
    offset = (page - 1) * page_size
    items = query.offset(offset).limit(page_size).all()
    
    total_pages = (total + page_size - 1) // page_size
    
    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages
    }


@router.get("/{product_id}", response_model=schemas.Product)
def get_product(product_id: int, db: Session = Depends(get_db)):
    """
    Get a single product by ID
    """
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return product


@router.post("", response_model=schemas.Product, status_code=201)
def create_product(product: schemas.ProductCreate, db: Session = Depends(get_db)):
    """
    Create a new product
    """
    # Check if SKU already exists (case-insensitive)
    existing = db.query(Product).filter(
        func.lower(Product.sku) == product.sku.lower()
    ).first()
    
    if existing:
        raise HTTPException(
            status_code=400, 
            detail=f"Product with SKU '{product.sku}' already exists"
        )
    
    db_product = Product(**product.model_dump())
    db.add(db_product)
    db.commit()
    db.refresh(db_product)
    
    # Trigger webhooks asynchronously
    trigger_webhooks.delay('product.created', {
        'id': db_product.id,
        'sku': db_product.sku,
        'name': db_product.name
    })
    
    return db_product


@router.put("/{product_id}", response_model=schemas.Product)
def update_product(
    product_id: int,
    product: schemas.ProductUpdate,
    db: Session = Depends(get_db)
):
    """
    Update an existing product
    """
    db_product = db.query(Product).filter(Product.id == product_id).first()
    if not db_product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    # If SKU is being updated, check for conflicts
    if product.sku and product.sku.lower() != db_product.sku.lower():
        existing = db.query(Product).filter(
            func.lower(Product.sku) == product.sku.lower()
        ).first()
        if existing:
            raise HTTPException(
                status_code=400,
                detail=f"Product with SKU '{product.sku}' already exists"
            )
    
    # Update fields
    update_data = product.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_product, field, value)
    
    db.commit()
    db.refresh(db_product)
    
    # Trigger webhooks asynchronously
    trigger_webhooks.delay('product.updated', {
        'id': db_product.id,
        'sku': db_product.sku,
        'name': db_product.name
    })
    
    return db_product


@router.delete("/{product_id}", status_code=204)
def delete_product(product_id: int, db: Session = Depends(get_db)):
    """
    Delete a product by ID
    """
    db_product = db.query(Product).filter(Product.id == product_id).first()
    if not db_product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    product_data = {
        'id': db_product.id,
        'sku': db_product.sku,
        'name': db_product.name
    }
    
    db.delete(db_product)
    db.commit()
    
    # Trigger webhooks asynchronously
    trigger_webhooks.delay('product.deleted', product_data)
    
    return None


@router.delete("", status_code=200)
def delete_all_products(db: Session = Depends(get_db)):
    """
    Delete all products (use with caution!)
    """
    count = db.query(Product).count()
    db.query(Product).delete()
    db.commit()
    
    return {"message": f"Successfully deleted {count} products"}
