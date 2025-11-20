"""
Upload API endpoints for CSV processing
"""
import os
import uuid
from fastapi import APIRouter, UploadFile, File, HTTPException
from app.schemas import upload as schemas
from app.tasks import celery_app, process_csv

router = APIRouter(prefix="/upload", tags=["upload"])

UPLOAD_DIR = os.getenv("UPLOAD_DIR", "/tmp/uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)


@router.post("", response_model=schemas.UploadResponse)
async def upload_csv(file: UploadFile = File(...)):
    """
    Upload a CSV file for processing
    Returns a task ID that can be used to track progress
    """
    # Validate file type
    if not file.filename.endswith('.csv'):
        raise HTTPException(
            status_code=400,
            detail="Only CSV files are allowed"
        )
    
    # Generate unique filename
    file_id = str(uuid.uuid4())
    file_path = os.path.join(UPLOAD_DIR, f"{file_id}.csv")
    
    # Save file to disk
    try:
        with open(file_path, "wb") as buffer:
            content = await file.read()
            buffer.write(content)
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to save file: {str(e)}"
        )
    
    # Queue the processing task
    task = process_csv.delay(file_path)
    
    return {
        "task_id": task.id,
        "message": "File uploaded successfully. Processing started.",
        "status": "queued"
    }


@router.get("/status/{task_id}", response_model=schemas.TaskStatus)
def get_task_status(task_id: str):
    """
    Get the status of a processing task
    """
    task = celery_app.AsyncResult(task_id)
    
    if task.state == 'PENDING':
        response = {
            'task_id': task_id,
            'status': 'PENDING',
            'progress': 0,
            'message': 'Task is waiting to be processed'
        }
    elif task.state == 'PROCESSING':
        info = task.info or {}
        response = {
            'task_id': task_id,
            'status': 'PROCESSING',
            'progress': info.get('progress', 0),
            'current': info.get('current', 0),
            'total': info.get('total', 0),
            'message': info.get('message', 'Processing...')
        }
    elif task.state == 'SUCCESS':
        result = task.result or {}
        response = {
            'task_id': task_id,
            'status': 'SUCCESS',
            'progress': 100,
            'message': result.get('message', 'Processing completed successfully'),
            'result': result
        }
    elif task.state == 'FAILURE':
        response = {
            'task_id': task_id,
            'status': 'FAILURE',
            'progress': 0,
            'message': 'Task failed',
            'error': str(task.info)
        }
    else:
        response = {
            'task_id': task_id,
            'status': task.state,
            'message': f'Task state: {task.state}'
        }
    
    return response
