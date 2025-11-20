"""
Webhook CRUD API endpoints
"""
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List
import httpx
import time
from app.database import get_db
from app.models import Webhook
from app.schemas import webhook as schemas

router = APIRouter(prefix="/webhooks", tags=["webhooks"])


@router.get("", response_model=List[schemas.Webhook])
def list_webhooks(db: Session = Depends(get_db)):
    """
    Get all webhooks
    """
    return db.query(Webhook).all()


@router.get("/{webhook_id}", response_model=schemas.Webhook)
def get_webhook(webhook_id: int, db: Session = Depends(get_db)):
    """
    Get a single webhook by ID
    """
    webhook = db.query(Webhook).filter(Webhook.id == webhook_id).first()
    if not webhook:
        raise HTTPException(status_code=404, detail="Webhook not found")
    return webhook


@router.post("", response_model=schemas.Webhook, status_code=201)
def create_webhook(webhook: schemas.WebhookCreate, db: Session = Depends(get_db)):
    """
    Create a new webhook
    """
    db_webhook = Webhook(**webhook.model_dump())
    db.add(db_webhook)
    db.commit()
    db.refresh(db_webhook)
    return db_webhook


@router.put("/{webhook_id}", response_model=schemas.Webhook)
def update_webhook(
    webhook_id: int,
    webhook: schemas.WebhookUpdate,
    db: Session = Depends(get_db)
):
    """
    Update an existing webhook
    """
    db_webhook = db.query(Webhook).filter(Webhook.id == webhook_id).first()
    if not db_webhook:
        raise HTTPException(status_code=404, detail="Webhook not found")
    
    update_data = webhook.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_webhook, field, value)
    
    db.commit()
    db.refresh(db_webhook)
    return db_webhook


@router.delete("/{webhook_id}", status_code=204)
def delete_webhook(webhook_id: int, db: Session = Depends(get_db)):
    """
    Delete a webhook
    """
    db_webhook = db.query(Webhook).filter(Webhook.id == webhook_id).first()
    if not db_webhook:
        raise HTTPException(status_code=404, detail="Webhook not found")
    
    db.delete(db_webhook)
    db.commit()
    return None


@router.post("/{webhook_id}/test", response_model=schemas.WebhookTest)
async def test_webhook(webhook_id: int, db: Session = Depends(get_db)):
    """
    Test a webhook by sending a test payload
    """
    webhook = db.query(Webhook).filter(Webhook.id == webhook_id).first()
    if not webhook:
        raise HTTPException(status_code=404, detail="Webhook not found")
    
    test_payload = {
        'event_type': webhook.event_type,
        'test': True,
        'data': {
            'message': 'This is a test webhook event',
            'timestamp': time.time()
        }
    }
    
    try:
        start_time = time.time()
        
        headers = webhook.headers or {}
        headers['Content-Type'] = 'application/json'
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                webhook.url,
                json=test_payload,
                headers=headers,
                timeout=10.0
            )
        
        response_time = time.time() - start_time
        
        return {
            'status_code': response.status_code,
            'response_time': round(response_time, 3),
            'success': response.status_code < 400,
            'message': f'Webhook test successful. Response: {response.status_code}'
        }
        
    except httpx.TimeoutException:
        return {
            'status_code': 0,
            'response_time': 10.0,
            'success': False,
            'message': 'Webhook test failed: Request timeout'
        }
    except Exception as e:
        return {
            'status_code': 0,
            'response_time': 0,
            'success': False,
            'message': f'Webhook test failed: {str(e)}'
        }
