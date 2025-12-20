"""Unit tests for PromptManager."""
import pytest
from src.core.prompt_manager import PromptManager
from src.models.prompt import Prompt


def test_create_prompt(db_session, sample_prompt_data):
    """Test creating a prompt."""
    manager = PromptManager(db_session)
    prompt = manager.create_prompt(
        name=sample_prompt_data["name"],
        description=sample_prompt_data["description"],
        template=sample_prompt_data["template"],
        input_schema=sample_prompt_data["input_schema"],
        output_schema=sample_prompt_data["output_schema"],
    )
    
    assert prompt.id is not None
    assert prompt.name == sample_prompt_data["name"]
    assert prompt.current_version == "1.0.0"


def test_get_prompt(db_session, sample_prompt_data):
    """Test getting a prompt."""
    manager = PromptManager(db_session)
    created = manager.create_prompt(
        name=sample_prompt_data["name"],
        template=sample_prompt_data["template"],
    )
    
    retrieved = manager.get_prompt(created.id)
    assert retrieved is not None
    assert retrieved.id == created.id
    assert retrieved.name == sample_prompt_data["name"]


def test_create_version(db_session, sample_prompt_data):
    """Test creating a prompt version."""
    manager = PromptManager(db_session)
    prompt = manager.create_prompt(
        name=sample_prompt_data["name"],
        template=sample_prompt_data["template"],
    )
    
    version = manager.create_version(
        prompt_id=prompt.id,
        template="Updated template: {question}",
        version="1.1.0",
    )
    
    assert version.id is not None
    assert version.version == "1.1.0"
    assert version.prompt_id == prompt.id


def test_get_diff(db_session, sample_prompt_data):
    """Test getting diff between versions."""
    manager = PromptManager(db_session)
    prompt = manager.create_prompt(
        name=sample_prompt_data["name"],
        template="Original: {question}",
    )
    
    v1 = manager.get_version(prompt.id, "1.0.0")
    manager.create_version(
        prompt_id=prompt.id,
        template="Updated: {question}",
        version="1.1.0",
    )
    
    diff = manager.get_diff(prompt.id, "1.0.0", "1.1.0")
    assert "diff" in diff
    assert diff["version1"] == "1.0.0"
    assert diff["version2"] == "1.1.0"

