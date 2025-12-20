"""Prompt management API endpoints."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from src.database.connection import get_db
from src.core.prompt_manager import PromptManager

router = APIRouter(prefix="/prompts", tags=["prompts"])


class PromptCreate(BaseModel):
    name: str
    description: Optional[str] = None
    template: Optional[str] = None
    input_schema: Optional[Dict[str, Any]] = None
    output_schema: Optional[Dict[str, Any]] = None
    metadata: Optional[Dict[str, Any]] = None


class VersionCreate(BaseModel):
    template: str
    version: Optional[str] = None
    input_schema: Optional[Dict[str, Any]] = None
    output_schema: Optional[Dict[str, Any]] = None
    status: str = "draft"
    parent_version_id: Optional[int] = None
    promotion_reason: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class PromoteRequest(BaseModel):
    reason: Optional[str] = None


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_prompt(
    prompt_data: PromptCreate,
    db: Session = Depends(get_db),
):
    """Create a new prompt with versioned template."""
    manager = PromptManager(db)
    try:
        prompt = manager.create_prompt(
            name=prompt_data.name,
            description=prompt_data.description,
            template=prompt_data.template,
            input_schema=prompt_data.input_schema,
            output_schema=prompt_data.output_schema,
            metadata=prompt_data.metadata,
        )
        return {
            "id": prompt.id,
            "name": prompt.name,
            "description": prompt.description,
            "current_version": prompt.current_version,
            "created_at": prompt.created_at.isoformat(),
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("")
async def list_prompts(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    """List all prompts."""
    manager = PromptManager(db)
    prompts = manager.list_prompts(skip=skip, limit=limit)
    return [
        {
            "id": p.id,
            "name": p.name,
            "description": p.description,
            "current_version": p.current_version,
            "created_at": p.created_at.isoformat(),
        }
        for p in prompts
    ]


@router.get("/{prompt_id}")
async def get_prompt(
    prompt_id: int,
    db: Session = Depends(get_db),
):
    """Get prompt by ID with full metadata."""
    manager = PromptManager(db)
    prompt = manager.get_prompt(prompt_id)
    if not prompt:
        raise HTTPException(status_code=404, detail="Prompt not found")
    
    current_version = manager.get_current_version(prompt_id)
    
    return {
        "id": prompt.id,
        "name": prompt.name,
        "description": prompt.description,
        "current_version": prompt.current_version,
        "created_at": prompt.created_at.isoformat(),
        "updated_at": prompt.updated_at.isoformat(),
        "current_version_details": {
            "version": current_version.version if current_version else None,
            "status": current_version.status if current_version else None,
            "has_input_schema": current_version.input_schema is not None if current_version else False,
            "has_output_schema": current_version.output_schema is not None if current_version else False,
        } if current_version else None,
    }


@router.post("/{prompt_id}/versions", status_code=status.HTTP_201_CREATED)
async def create_version(
    prompt_id: int,
    version_data: VersionCreate,
    db: Session = Depends(get_db),
):
    """Create a new prompt version with schema validation."""
    manager = PromptManager(db)
    try:
        version = manager.create_version(
            prompt_id=prompt_id,
            template=version_data.template,
            version=version_data.version,
            input_schema=version_data.input_schema,
            output_schema=version_data.output_schema,
            status=version_data.status,
            parent_version_id=version_data.parent_version_id,
            promotion_reason=version_data.promotion_reason,
            metadata=version_data.metadata,
        )
        return {
            "id": version.id,
            "prompt_id": version.prompt_id,
            "version": version.version,
            "status": version.status,
            "created_at": version.created_at.isoformat(),
            "has_input_schema": version.input_schema is not None,
            "has_output_schema": version.output_schema is not None,
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/{prompt_id}/versions")
async def list_versions(
    prompt_id: int,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    """List all versions of a prompt."""
    manager = PromptManager(db)
    versions = manager.list_versions(prompt_id, skip=skip, limit=limit)
    return [
        {
            "id": v.id,
            "version": v.version,
            "status": v.status,
            "created_at": v.created_at.isoformat(),
            "created_by": v.created_by,
            "parent_version_id": v.parent_version_id,
            "has_input_schema": v.input_schema is not None,
            "has_output_schema": v.output_schema is not None,
        }
        for v in versions
    ]


@router.get("/{prompt_id}/versions/{version}")
async def get_version(
    prompt_id: int,
    version: str,
    db: Session = Depends(get_db),
):
    """Get specific prompt version with full details."""
    manager = PromptManager(db)
    version_obj = manager.get_version(prompt_id, version)
    if not version_obj:
        raise HTTPException(status_code=404, detail="Version not found")
    
    # Get metadata
    metadata = manager.get_version_metadata(prompt_id, version)
    
    return {
        "id": version_obj.id,
        "prompt_id": version_obj.prompt_id,
        "version": version_obj.version,
        "template": version_obj.template,
        "input_schema": version_obj.input_schema,
        "output_schema": version_obj.output_schema,
        "status": version_obj.status,
        "parent_version_id": version_obj.parent_version_id,
        "promotion_reason": version_obj.promotion_reason,
        "metadata": metadata,
        "created_at": version_obj.created_at.isoformat(),
    }


@router.post("/{prompt_id}/versions/{version}/promote")
async def promote_specific_version(
    prompt_id: int,
    version: str,
    request: PromoteRequest,
    db: Session = Depends(get_db),
):
    """Promote a specific version to active."""
    manager = PromptManager(db)
    try:
        promoted = manager.promote_version(
            prompt_id=prompt_id,
            version=version,
            reason=request.reason,
        )
        return {
            "id": promoted.id,
            "version": promoted.version,
            "status": promoted.status,
            "promotion_reason": promoted.promotion_reason,
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/{prompt_id}/diff/{version1}/{version2}")
async def get_diff(
    prompt_id: int,
    version1: str,
    version2: str,
    db: Session = Depends(get_db),
):
    """Get diff between two versions."""
    manager = PromptManager(db)
    try:
        diff = manager.get_diff(prompt_id, version1, version2)
        return diff
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/{prompt_id}/lineage")
async def get_lineage(
    prompt_id: int,
    db: Session = Depends(get_db),
):
    """Get version lineage tree for a prompt."""
    manager = PromptManager(db)
    try:
        lineage = manager.get_lineage(prompt_id)
        return lineage
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{prompt_id}/versions/{version}/metadata")
async def get_version_metadata(
    prompt_id: int,
    version: str,
    db: Session = Depends(get_db),
):
    """Get full metadata for a specific version."""
    manager = PromptManager(db)
    metadata = manager.get_version_metadata(prompt_id, version)
    if not metadata:
        raise HTTPException(status_code=404, detail="Version not found")
    return metadata


class RollbackRequest(BaseModel):
    reason: Optional[str] = None


@router.post("/{prompt_id}/rollback/{target_version}")
async def rollback_version(
    prompt_id: int,
    target_version: str,
    request: RollbackRequest,
    db: Session = Depends(get_db),
):
    """
    Rollback to a previous version (quick revert in production).
    
    This endpoint allows quick reversion to a previous version when regressions
    are detected in production. Creates an audit trail of the rollback.
    """
    manager = PromptManager(db)
    try:
        rolled_back = manager.rollback_version(
            prompt_id=prompt_id,
            target_version=target_version,
            reason=request.reason or "Production rollback - regression detected",
        )
        return {
            "id": rolled_back.id,
            "version": rolled_back.version,
            "status": rolled_back.status,
            "promotion_reason": rolled_back.promotion_reason,
            "message": f"Successfully rolled back to version {target_version}",
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
