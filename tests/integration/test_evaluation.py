"""Integration tests for evaluation pipeline."""
import pytest
from src.core.evaluation_manager import EvaluationManager
from src.core.prompt_manager import PromptManager
from src.providers.factory import ProviderType


@pytest.mark.asyncio
async def test_create_dataset(db_session, sample_dataset_data):
    """Test creating an evaluation dataset."""
    manager = EvaluationManager(db_session)
    dataset = manager.create_dataset(
        name=sample_dataset_data["name"],
        description=sample_dataset_data["description"],
        test_cases=sample_dataset_data["test_cases"],
    )
    
    assert dataset.id is not None
    assert dataset.name == sample_dataset_data["name"]
    assert len(dataset.test_cases) == len(sample_dataset_data["test_cases"])


@pytest.mark.asyncio
async def test_evaluation_flow(db_session):
    """Test complete evaluation flow (requires mocking LLM calls)."""
    # This test would require mocking the LLM provider
    # For now, we'll just test the dataset creation
    manager = EvaluationManager(db_session)
    prompt_manager = PromptManager(db_session)
    
    # Create prompt
    prompt = prompt_manager.create_prompt(
        name="test_prompt",
        template="Answer: {question}",
    )
    
    # Create dataset
    dataset = manager.create_dataset(
        name="test_dataset",
        description="Test",
        test_cases=[
            {"input": {"question": "test"}, "expected_output": {"answer": "test"}},
        ],
    )
    
    assert prompt.id is not None
    assert dataset.id is not None

