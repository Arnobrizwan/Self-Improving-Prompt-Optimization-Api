"""Inference API endpoints."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, Dict, Any
import json
from src.database.connection import get_db
from src.core.prompt_manager import PromptManager
from src.providers.factory import create_provider, ProviderType
from src.utils.schema_validator import validate_input_schema, validate_output_schema
from config.settings import settings

router = APIRouter(prefix="/inference", tags=["inference"])


class InferenceRequest(BaseModel):
    prompt_id: int
    version: Optional[str] = None  # Uses current version if not specified
    input_data: Dict[str, Any]
    provider_type: str = "openai"
    model: Optional[str] = None
    temperature: Optional[float] = None
    max_tokens: Optional[int] = None
    validate_input: bool = True  # Validate input against schema
    validate_output: bool = True  # Validate output against schema


@router.post("")
async def generate(
    request: InferenceRequest,
    db: Session = Depends(get_db),
):
    """
    Generate a response using a versioned prompt.
    
    This is a stable inference API that:
    - Validates input against the prompt's input schema
    - Uses the specified version (or current active version)
    - Validates output against the prompt's output schema
    - Returns structured response with metadata
    """
    manager = PromptManager(db)
    
    # Get prompt version
    if request.version:
        version = manager.get_version(request.prompt_id, request.version)
    else:
        version = manager.get_current_version(request.prompt_id)
    
    if not version:
        raise HTTPException(status_code=404, detail="Prompt version not found")
    
    # Validate input against schema if enabled
    if request.validate_input and version.input_schema:
        is_valid, error_msg = validate_input_schema(request.input_data, version.input_schema)
        if not is_valid:
            raise HTTPException(
                status_code=400,
                detail=f"Input validation failed: {error_msg}"
            )
    
    # Format prompt template
    try:
        formatted_prompt = version.template.format(**request.input_data)
    except KeyError as e:
        raise HTTPException(
            status_code=400,
            detail=f"Missing required input parameter: {e}"
        )
    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail=f"Template formatting error: {str(e)}"
        )
    
    # Create provider
    try:
        provider_type = ProviderType(request.provider_type.lower())
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid provider type: {request.provider_type}")
    
    provider = create_provider(provider_type, model=request.model)
    
    # Generate response
    try:
        response = await provider.generate(
            prompt=formatted_prompt,
            temperature=request.temperature if request.temperature is not None else settings.DEFAULT_TEMPERATURE,
            max_tokens=request.max_tokens or settings.DEFAULT_MAX_TOKENS,
        )
        
        output_content = response.content
        output_valid = True
        validation_error = None
        parsed_output = None
        
        # Validate output against schema if enabled
        if request.validate_output and version.output_schema:
            output_valid, validation_error, parsed_output = validate_output_schema(
                output_content,
                version.output_schema
            )
        
        return {
            "output": output_content,
            "parsed_output": parsed_output,  # Parsed JSON if validation succeeded
            "model": response.model,
            "provider": response.provider.value,
            "usage": response.usage,
            "cost": response.cost,
            "finish_reason": response.finish_reason,
            "prompt_version": version.version,
            "prompt_version_id": version.id,
            "output_valid": output_valid,
            "validation_error": validation_error,
            "metadata": {
                "prompt_id": request.prompt_id,
                "version": version.version,
                "status": version.status,
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Generation failed: {str(e)}")

