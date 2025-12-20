"""Pytest configuration and fixtures."""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from src.database.connection import Base, get_db
from src.models import prompt, evaluation, improvement


@pytest.fixture(scope="function")
def db_session():
    """Create a test database session."""
    # Use in-memory SQLite for testing
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(engine)


@pytest.fixture
def client(db_session):
    """Create a test client."""
    from fastapi.testclient import TestClient
    from src.main import app
    
    def override_get_db():
        try:
            yield db_session
        finally:
            pass
    
    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()


@pytest.fixture
def sample_prompt_data():
    """Sample prompt data for testing."""
    return {
        "name": "test_prompt",
        "description": "Test prompt",
        "template": "You are a helpful assistant. Answer: {question}",
        "input_schema": {
            "type": "object",
            "properties": {
                "question": {"type": "string"}
            },
            "required": ["question"]
        },
        "output_schema": {
            "type": "object",
            "properties": {
                "answer": {"type": "string"}
            }
        },
    }


@pytest.fixture
def sample_dataset_data():
    """Sample dataset data for testing."""
    return {
        "name": "test_dataset",
        "description": "Test dataset",
        "test_cases": [
            {
                "input": {"question": "What is 2+2?"},
                "expected_output": {"answer": "4"},
            },
            {
                "input": {"question": "What is the capital of France?"},
                "expected_output": {"answer": "Paris"},
            },
        ],
    }

