
from pydantic import BaseModel, Field, validator
from datetime import datetime
from typing import Optional
from app.models import TaskStatus


class TaskCreate(BaseModel):
    """Request schema for creating a new task"""
    title: str = Field(..., min_length=1, max_length=200, description="Task title")
    description: str = Field(..., min_length=10, max_length=2000, description="Detailed task description")
    status: Optional[TaskStatus] = Field(default=TaskStatus.PENDING, description="Task status")
    
    @validator('title')
    def title_not_empty(cls, v):
        if not v or v.strip() == "":
            raise ValueError('Title cannot be empty or whitespace')
        return v.strip()
    
    @validator('description')
    def description_meaningful(cls, v):
        if not v or v.strip() == "":
            raise ValueError('Description cannot be empty or whitespace')
        if len(v.strip()) < 10:
            raise ValueError('Description must be at least 10 characters long')
        return v.strip()
    
    class Config:
        schema_extra = {
            "example": {
                "title": "Build REST API",
                "description": "Develop a FastAPI REST API service with PostgreSQL integration and external API calls to Gemini for AI-powered summaries",
                "status": "pending"
            }
        }


class TaskUpdate(BaseModel):
    """Request schema for updating an existing task"""
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = Field(None, min_length=10, max_length=2000)
    status: Optional[TaskStatus] = None
    
    @validator('title')
    def title_not_empty(cls, v):
        if v is not None and (not v or v.strip() == ""):
            raise ValueError('Title cannot be empty or whitespace')
        return v.strip() if v else v
    
    @validator('description')
    def description_meaningful(cls, v):
        if v is not None:
            if not v or v.strip() == "":
                raise ValueError('Description cannot be empty or whitespace')
            if len(v.strip()) < 10:
                raise ValueError('Description must be at least 10 characters long')
        return v.strip() if v else v
    
    class Config:
        schema_extra = {
            "example": {
                "title": "Build REST API - Updated",
                "description": "Develop a comprehensive FastAPI REST API service with PostgreSQL, external API integration, and comprehensive testing",
                "status": "completed"
            }
        }


class TaskResponse(BaseModel):
    """Response schema for task operations"""
    id: int
    title: str
    description: str
    summary: Optional[str]
    status: TaskStatus
    created_at: datetime
    updated_at: datetime
    
    class Config:
        orm_mode = True
        schema_extra = {
            "example": {
                "id": 1,
                "title": "Build REST API",
                "description": "Develop a FastAPI REST API service with PostgreSQL integration",
                "summary": "Create a FastAPI backend with database and external API integration",
                "status": "pending",
                "created_at": "2024-01-15T10:30:00",
                "updated_at": "2024-01-15T10:30:00"
            }
        }