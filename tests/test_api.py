
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool
from unittest.mock import patch, AsyncMock

from app.main import app
from app.database import get_session
from app.models import Base, Task, TaskStatus


# Create in-memory SQLite database for testing
@pytest.fixture(name="session")
def session_fixture():
    """
    Create a test database session
    Uses in-memory SQLite for fast, isolated tests
    """
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture(name="client")
def client_fixture(session: Session):
    """
    Create a test client with database dependency override
    """
    def get_session_override():
        try:
            yield session
        finally:
            pass

    app.dependency_overrides[get_session] = get_session_override
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()


@pytest.fixture
def mock_gemini():
    """
    Mock Gemini API calls for testing
    Prevents actual API calls during tests
    """
    with patch("app.routes.generate_summary", new_callable=AsyncMock) as mock:
        mock.return_value = "Test AI-generated summary"
        yield mock


# Test Cases

def test_read_root(client: TestClient):
    """Test the root health check endpoint"""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "version" in data


def test_health_check(client: TestClient):
    """Test the health check endpoint"""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_create_task_success(client: TestClient, mock_gemini):
    """Test successful task creation with mocked Gemini API"""
    task_data = {
        "title": "Test Task",
        "description": "This is a test task description with sufficient length",
        "status": "pending"
    }
    
    response = client.post("/tasks", json=task_data)
    
    assert response.status_code == 201
    data = response.json()
    assert data["title"] == task_data["title"]
    assert data["description"] == task_data["description"]
    assert data["summary"] == "Test AI-generated summary"
    assert data["status"] == "pending"
    assert "id" in data
    assert "created_at" in data
    
    # Verify Gemini API was called
    mock_gemini.assert_called_once()


def test_create_task_validation_error_short_title(client: TestClient):
    """Test validation error for empty title"""
    task_data = {
        "title": "",
        "description": "This is a valid description",
        "status": "pending"
    }
    
    response = client.post("/tasks", json=task_data)
    assert response.status_code == 422


def test_create_task_validation_error_short_description(client: TestClient):
    """Test validation error for too short description"""
    task_data = {
        "title": "Valid Title",
        "description": "Short",
        "status": "pending"
    }
    
    response = client.post("/tasks", json=task_data)
    assert response.status_code == 422


def test_create_task_invalid_status(client: TestClient):
    """Test validation error for invalid status"""
    task_data = {
        "title": "Valid Title",
        "description": "This is a valid description",
        "status": "invalid_status"
    }
    
    response = client.post("/tasks", json=task_data)
    assert response.status_code == 422


def test_get_task_success(client: TestClient, session: Session, mock_gemini):
    """Test retrieving an existing task"""
    # Create a task first using SQLAlchemy
    task = Task(
        title="Test Task",
        description="Test description for retrieval",
        summary="Test summary",
        status=TaskStatus.PENDING
    )
    session.add(task)
    session.commit()
    session.refresh(task)
    
    # Retrieve the task via API
    response = client.get(f"/tasks/{task.id}")
    
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == task.id
    assert data["title"] == task.title
    assert data["description"] == task.description


def test_get_task_not_found(client: TestClient):
    """Test 404 error when task doesn't exist"""
    response = client.get("/tasks/999")
    
    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()


def test_update_task_success(client: TestClient, session: Session, mock_gemini):
    """Test successful task update"""
    # Create a task first
    task = Task(
        title="Original Title",
        description="Original description that is long enough",
        summary="Original summary",
        status=TaskStatus.PENDING
    )
    session.add(task)
    session.commit()
    session.refresh(task)
    
    # Update the task
    update_data = {
        "title": "Updated Title",
        "status": "completed"
    }
    
    response = client.put(f"/tasks/{task.id}", json=update_data)
    
    assert response.status_code == 200
    data = response.json()
    assert data["title"] == "Updated Title"
    assert data["status"] == "completed"
    assert data["description"] == task.description  # Unchanged


def test_update_task_with_description(client: TestClient, session: Session, mock_gemini):
    """Test task update that triggers summary regeneration"""
    # Create a task first
    task = Task(
        title="Original Title",
        description="Original description that is long enough",
        summary="Original summary",
        status=TaskStatus.PENDING
    )
    session.add(task)
    session.commit()
    session.refresh(task)
    
    # Update with new description
    update_data = {
        "description": "Updated description that is also long enough to pass validation"
    }
    
    response = client.put(f"/tasks/{task.id}", json=update_data)
    
    assert response.status_code == 200
    data = response.json()
    assert data["description"] == update_data["description"]
    assert data["summary"] == "Test AI-generated summary"  # Regenerated
    
    # Verify Gemini API was called for regeneration
    mock_gemini.assert_called_once()


def test_update_task_not_found(client: TestClient):
    """Test 404 error when updating non-existent task"""
    update_data = {
        "title": "Updated Title"
    }
    
    response = client.put("/tasks/999", json=update_data)
    assert response.status_code == 404


def test_delete_task_success(client: TestClient, session: Session):
    """Test successful task deletion"""
    # Create a task first
    task = Task(
        title="Task to Delete",
        description="This task will be deleted",
        summary="Summary",
        status=TaskStatus.PENDING
    )
    session.add(task)
    session.commit()
    session.refresh(task)
    task_id = task.id
    
    # Delete the task
    response = client.delete(f"/tasks/{task_id}")
    
    assert response.status_code == 204
    
    # Verify task is deleted
    deleted_task = session.query(Task).filter(Task.id == task_id).first()
    assert deleted_task is None


def test_delete_task_not_found(client: TestClient):
    """Test 404 error when deleting non-existent task"""
    response = client.delete("/tasks/999")
    assert response.status_code == 404


def test_gemini_api_failure(client: TestClient, session: Session):
    """Test handling of Gemini API failure"""
    with patch("app.routes.generate_summary", new_callable=AsyncMock) as mock:
        from app.gemini_client import GeminiAPIError
        mock.side_effect = GeminiAPIError("API unavailable")
        
        task_data = {
            "title": "Test Task",
            "description": "This is a test task description",
            "status": "pending"
        }
        
        response = client.post("/tasks", json=task_data)
        
        assert response.status_code == 503
        assert "unavailable" in response.json()["detail"].lower()


def test_task_lifecycle(client: TestClient, mock_gemini):
    """Integration test: Create, Read, Update, Delete lifecycle"""
    # 1. Create
    create_data = {
        "title": "Lifecycle Test",
        "description": "Testing complete task lifecycle",
        "status": "pending"
    }
    create_response = client.post("/tasks", json=create_data)
    assert create_response.status_code == 201
    task_id = create_response.json()["id"]
    
    # 2. Read
    read_response = client.get(f"/tasks/{task_id}")
    assert read_response.status_code == 200
    assert read_response.json()["title"] == "Lifecycle Test"
    
    # 3. Update
    update_data = {"status": "completed"}
    update_response = client.put(f"/tasks/{task_id}", json=update_data)
    assert update_response.status_code == 200
    assert update_response.json()["status"] == "completed"
    
    # 4. Delete
    delete_response = client.delete(f"/tasks/{task_id}")
    assert delete_response.status_code == 204
    
    # 5. Verify deletion
    verify_response = client.get(f"/tasks/{task_id}")
    assert verify_response.status_code == 404


def test_sqlalchemy_query_operations(session: Session):
    """Test direct SQLAlchemy query operations"""
    # Test creating multiple tasks
    task1 = Task(
        title="Task 1",
        description="First task description",
        summary="Summary 1",
        status=TaskStatus.PENDING
    )
    task2 = Task(
        title="Task 2",
        description="Second task description",
        summary="Summary 2",
        status=TaskStatus.COMPLETED
    )
    
    session.add(task1)
    session.add(task2)
    session.commit()
    
    # Test query all
    all_tasks = session.query(Task).all()
    assert len(all_tasks) == 2
    
    # Test filter by status
    pending_tasks = session.query(Task).filter(Task.status == TaskStatus.PENDING).all()
    assert len(pending_tasks) == 1
    assert pending_tasks[0].title == "Task 1"
    
    # Test filter by title (like query)
    filtered = session.query(Task).filter(Task.title.like("%Task%")).all()
    assert len(filtered) == 2