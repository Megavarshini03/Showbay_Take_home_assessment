from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from app.config import get_settings
from app.models import Base

settings = get_settings()

# Create database engine
# pool_pre_ping=True ensures connections are valid before using them
# echo=True in development shows SQL queries (helpful for debugging)
engine = create_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=10
)

# Create session factory
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)


def create_db_and_tables():
    """
    Create all database tables
    Called on application startup
    """
    Base.metadata.create_all(bind=engine)


def get_session():
    """
    Dependency for database sessions
    Yields a session and ensures it's closed after use
    
    Usage in FastAPI:
        @app.get("/items")
        def get_items(db: Session = Depends(get_session)):
            return db.query(Item).all()
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()