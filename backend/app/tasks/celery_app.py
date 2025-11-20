"""
Celery configuration and task definitions
"""
import os
import csv
import time
from celery import Celery
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session
from dotenv import load_dotenv
from app.database import SessionLocal, engine
from app.models import Product

# Load environment variables from .env file
load_dotenv()

# Initialize Celery
celery_app = Celery(
    "product_importer",
    broker=os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0"),
    backend=os.getenv("CELERY_RESULT_BACKEND", "redis://localhost:6379/0")
)

celery_app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    task_track_started=True,
    task_send_sent_event=True,
    worker_send_task_events=True,
    result_expires=3600,
)


@celery_app.task(bind=True, name='app.tasks.process_csv')
def process_csv(self, file_path: str, batch_size: int = 1000):
    """
    Process CSV file and import products to database
    Uses batch inserts with ON CONFLICT for efficient upserts
    """
    db: Session = SessionLocal()
    
    try:
        # Count total rows first
        with open(file_path, 'r', encoding='utf-8') as f:
            total_rows = sum(1 for _ in csv.DictReader(f))
        
        # Update initial status
        self.update_state(
            state='PROCESSING',
            meta={
                'current': 0,
                'total': total_rows,
                'progress': 0,
                'message': 'Starting CSV processing...'
            }
        )
        
        # Process CSV in batches
        processed = 0
        batch = []
        
        with open(file_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            
            for row in reader:
                # Normalize and validate row data
                product_data = {
                    'sku': row.get('sku', '').lower().strip(),
                    'name': row.get('name', '').strip(),
                    'description': row.get('description', '').strip() or None,
                    'is_active': row.get('is_active', 'true').lower() in ['true', '1', 'yes', 'active']
                }
                
                # Skip if SKU or name is missing
                if not product_data['sku'] or not product_data['name']:
                    continue
                
                batch.append(product_data)
                
                # Execute batch insert when batch size is reached
                if len(batch) >= batch_size:
                    _upsert_batch(db, batch)
                    processed += len(batch)
                    batch = []
                    
                    # Update progress
                    progress = int((processed / total_rows) * 100)
                    self.update_state(
                        state='PROCESSING',
                        meta={
                            'current': processed,
                            'total': total_rows,
                            'progress': progress,
                            'message': f'Processed {processed:,} of {total_rows:,} products'
                        }
                    )
            
            # Process remaining batch
            if batch:
                _upsert_batch(db, batch)
                processed += len(batch)
        
        db.commit()
        
        # Clean up uploaded file
        if os.path.exists(file_path):
            os.remove(file_path)
        
        return {
            'status': 'completed',
            'total': total_rows,
            'processed': processed,
            'message': f'Successfully imported {processed:,} products'
        }
        
    except Exception as e:
        db.rollback()
        raise Exception(f"Error processing CSV: {str(e)}")
    
    finally:
        db.close()


def _upsert_batch(db: Session, batch: list):
    """
    Perform batch upsert using PostgreSQL's ON CONFLICT
    This is much faster than checking for existence and updating
    
    Note: We deduplicate the batch by SKU, keeping the last occurrence
    to avoid the "cannot affect row a second time" error
    """
    # Deduplicate batch by SKU (keep last occurrence)
    deduplicated = {}
    for item in batch:
        deduplicated[item['sku']] = item
    
    # Convert back to list
    unique_batch = list(deduplicated.values())
    
    # Perform upsert
    stmt = insert(Product).values(unique_batch)
    stmt = stmt.on_conflict_do_update(
        index_elements=['sku'],
        set_={
            'name': stmt.excluded.name,
            'description': stmt.excluded.description,
            'is_active': stmt.excluded.is_active,
        }
    )
    db.execute(stmt)


@celery_app.task(name='app.tasks.trigger_webhooks')
def trigger_webhooks(event_type: str, product_data: dict):
    """
    Trigger all active webhooks for a given event type
    This runs asynchronously so it doesn't block the main request
    """
    import httpx
    from app.models import Webhook
    
    db: Session = SessionLocal()
    
    try:
        # Get all active webhooks for this event type
        webhooks = db.query(Webhook).filter(
            Webhook.event_type == event_type,
            Webhook.is_active == True
        ).all()
        
        results = []
        
        for webhook in webhooks:
            try:
                headers = webhook.headers or {}
                headers['Content-Type'] = 'application/json'
                
                response = httpx.post(
                    webhook.url,
                    json={
                        'event_type': event_type,
                        'data': product_data,
                        'timestamp': time.time()
                    },
                    headers=headers,
                    timeout=10.0
                )
                
                results.append({
                    'webhook_id': webhook.id,
                    'url': webhook.url,
                    'status_code': response.status_code,
                    'success': response.status_code < 400
                })
                
            except Exception as e:
                results.append({
                    'webhook_id': webhook.id,
                    'url': webhook.url,
                    'error': str(e),
                    'success': False
                })
        
        return results
        
    finally:
        db.close()
