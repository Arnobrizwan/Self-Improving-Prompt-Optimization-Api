"""Inference API endpoints."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, Dict, Any
from src.database.connection import get_db
from src.core.prompt_manager import PromptManager
from src.providers.factory import create_provider, ProviderType

router = APIRouter(prefix="/inference", tags=["inference"])


class InferenceRequest(BaseModel):
    prompt_id: int
    version: Optional[str] = None  # Uses current version if not specified
    input_data: Dict[str, Any]
    provider_type: str = "openai"
    model: Optional[str] = None
    temperature: float = 0.7
    max_tokens: Optional[int] = None


@router.post("")
async def generate(
    request: InferenceRequest,
    db: Session = Depends(get_db),
):
    """Generate a response using a prompt."""
    manager = PromptManager(db)
    
    # Get prompt version
    if request.version:
        version = manager.get_version(request.prompt_id, request.version)
    else:
        version = manager.get_current_version(request.prompt_id)
    
    if not version:
        raise HTTPException(status_code=404, detail="Prompt version not found")
    
    # Format prompt template
    try:
        formatted_prompt = version.template.format(**request.input_data)
    except KeyError as e:
        raise HTTPException(
            status_code=400,
            detail=f"Missing required input parameter: {e}"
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
            temperature=request.temperature,
            max_tokens=request.max_tokens,
        )
        
        return {
            "output": response.content,
            "model": response.model,
            "provider": response.provider.value,
            "usage": response.usage,
            "cost": response.cost,
            "finish_reason": response.finish_reason,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Generation failed: {str(e)}")

