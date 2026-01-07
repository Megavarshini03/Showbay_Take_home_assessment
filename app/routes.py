
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from datetime import datetime
import logging

from app.database import get_session
from app.models import Task
from app.schemas import TaskCreate, TaskUpdate, TaskResponse
from app.gemini_client import generate_summary, GeminiAPIError

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.post(
    "",
    response_model=TaskResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new task",
    description="Creates a new task and generates an AI summary using Gemini API"
)
async def create_task(
    task_data: TaskCreate,
    db: Session = Depends(get_session)
) -> TaskResponse:
    """
    Create a new task with AI-generated summary
    
    This endpoint demonstrates external API integration:
    1. Validates input data using Pydantic
    2. Calls Gemini API to generate a summary
    3. Saves task to PostgreSQL
    4. Returns the created task
    
    If Gemini API fails, returns 503 Service Unavailable
    """
    try:
        # Call external Gemini API to generate summary
        summary = await generate_summary(task_data.description)
        logger.info(f"Generated summary for task: {task_data.title}")
    except GeminiAPIError as e:
        logger.error(f"Failed to generate summary: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"External AI service unavailable: {str(e)}"
        )
    
    # Create task object using SQLAlchemy model
    task = Task(
        title=task_data.title,
        description=task_data.description,
        summary=summary,
        status=task_data.status
    )
    
    # Save to database
    db.add(task)
    db.commit()
    db.refresh(task)  # Refresh to get auto-generated fields like id
    
    logger.info(f"Created task with ID: {task.id}")
    return task


@router.get(
    "/{task_id}",
    response_model=TaskResponse,
    summary="Retrieve a task",
    description="Fetches a single task by ID from the database"
)
async def get_task(
    task_id: int,
    db: Session = Depends(get_session)
) -> TaskResponse:
    """
    Retrieve a specific task by ID
    
    Returns 404 if task doesn't exist
    """
    # SQLAlchemy query: SELECT * FROM task WHERE id = task_id
    task = db.query(Task).filter(Task.id == task_id).first()
    
    if not task:
        logger.warning(f"Task not found: {task_id}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task with id {task_id} not found"
        )
    
    return task


@router.put(
    "/{task_id}",
    response_model=TaskResponse,
    summary="Update a task",
    description="Updates an existing task and regenerates summary if description changes"
)
async def update_task(
    task_id: int,
    task_data: TaskUpdate,
    db: Session = Depends(get_session)
) -> TaskResponse:
    """
    Update an existing task
    
    If description is updated, regenerates the AI summary
    This demonstrates conditional external API usage
    """
    # SQLAlchemy query to get task
    task = db.query(Task).filter(Task.id == task_id).first()
    
    if not task:
        logger.warning(f"Task not found for update: {task_id}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task with id {task_id} not found"
        )
    
    # Check if description is being updated
    description_changed = False
    
    # Update fields if provided (only update what's in the request)
    if task_data.title is not None:
        task.title = task_data.title
    
    if task_data.description is not None:
        task.description = task_data.description
        description_changed = True
    
    if task_data.status is not None:
        task.status = task_data.status
    
    # Regenerate summary if description changed
    if description_changed:
        try:
            task.summary = await generate_summary(task.description)
            logger.info(f"Regenerated summary for task: {task_id}")
        except GeminiAPIError as e:
            logger.error(f"Failed to regenerate summary: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=f"External AI service unavailable: {str(e)}"
            )
    
    # Update timestamp (SQLAlchemy's onupdate handles this, but being explicit)
    task.updated_at = datetime.utcnow()
    
    # Commit changes to database
    db.commit()
    db.refresh(task)  # Refresh to get updated fields
    
    logger.info(f"Updated task: {task_id}")
    return task


@router.delete(
    "/{task_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a task",
    description="Permanently deletes a task from the database"
)
async def delete_task(
    task_id: int,
    db: Session = Depends(get_session)
) -> None:
    """
    Delete a task
    
    Returns 204 No Content on success
    Returns 404 if task doesn't exist
    """
    # SQLAlchemy query to get task
    task = db.query(Task).filter(Task.id == task_id).first()
    
    if not task:
        logger.warning(f"Task not found for deletion: {task_id}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task with id {task_id} not found"
        )
    
    # Delete from database
    db.delete(task)
    db.commit()
    
    logger.info(f"Deleted task: {task_id}")
    return None