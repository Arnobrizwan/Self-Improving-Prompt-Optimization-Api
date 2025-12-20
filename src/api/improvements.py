"""Improvement loop API endpoints."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from src.database.connection import get_db
from src.core.improvement_manager import ImprovementManager

router = APIRouter(prefix="/improvements", tags=["improvements"])


class ImprovementCycleRequest(BaseModel):
    prompt_id: int
    dataset_id: int
    created_by: Optional[str] = None


@router.post("/cycles", status_code=status.HTTP_201_CREATED)
async def run_improvement_cycle(
    request: ImprovementCycleRequest,
    db: Session = Depends(get_db),
):
    """Run a complete improvement cycle."""
    manager = ImprovementManager(db)
    try:
        cycle = await manager.run_improvement_cycle(
            prompt_id=request.prompt_id,
            dataset_id=request.dataset_id,
            created_by=request.created_by,
        )
        return {
            "id": cycle.id,
            "prompt_id": cycle.prompt_id,
            "status": cycle.status,
            "baseline_version_id": cycle.baseline_version_id,
            "candidate_version_id": cycle.candidate_version_id,
            "promotion_decision": cycle.promotion_decision,
            "promotion_reason": cycle.promotion_reason,
            "started_at": cycle.started_at.isoformat(),
            "completed_at": cycle.completed_at.isoformat() if cycle.completed_at else None,
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/cycles/{cycle_id}")
async def get_improvement_cycle(
    cycle_id: int,
    db: Session = Depends(get_db),
):
    """Get improvement cycle by ID."""
    manager = ImprovementManager(db)
    cycle = manager.get_improvement_cycle(cycle_id)
    if not cycle:
        raise HTTPException(status_code=404, detail="Improvement cycle not found")
    
    # Safely serialize evaluation_result and analysis_result
    # The model uses evaluation_result_json and analysis_result_json as column names
    evaluation_result = None
    analysis_result = None
    
    # Get evaluation_result from the JSONB column
    if hasattr(cycle, 'evaluation_result_json'):
        evaluation_result = cycle.evaluation_result_json
    elif hasattr(cycle, 'evaluation_result'):
        eval_result = cycle.evaluation_result
        try:
            if isinstance(eval_result, dict):
                evaluation_result = eval_result
            elif isinstance(eval_result, str):
                import json
                evaluation_result = json.loads(eval_result)
            else:
                evaluation_result = eval_result
        except Exception:
            evaluation_result = None
    
    # Get analysis_result from the JSONB column
    if hasattr(cycle, 'analysis_result_json'):
        analysis_result = cycle.analysis_result_json
    elif hasattr(cycle, 'analysis_result'):
        analysis_result = cycle.analysis_result
    
    return {
        "id": cycle.id,
        "prompt_id": cycle.prompt_id,
        "status": cycle.status,
        "baseline_version_id": cycle.baseline_version_id,
        "candidate_version_id": cycle.candidate_version_id,
        "analysis_result": analysis_result,
        "generation_rationale": cycle.generation_rationale,
        "evaluation_result": evaluation_result,
        "promotion_decision": cycle.promotion_decision,
        "promotion_reason": cycle.promotion_reason,
        "cost_estimate": float(cycle.cost_estimate) if cycle.cost_estimate else None,
        "actual_cost": float(cycle.actual_cost) if cycle.actual_cost else None,
        "started_at": cycle.started_at.isoformat(),
        "completed_at": cycle.completed_at.isoformat() if cycle.completed_at else None,
    }


@router.get("/cycles")
async def list_improvement_cycles(
    prompt_id: Optional[int] = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    """List improvement cycles."""
    manager = ImprovementManager(db)
    cycles = manager.list_improvement_cycles(prompt_id=prompt_id, skip=skip, limit=limit)
    
    return [
        {
            "id": c.id,
            "prompt_id": c.prompt_id,
            "status": c.status,
            "promotion_decision": c.promotion_decision,
            "started_at": c.started_at.isoformat(),
            "completed_at": c.completed_at.isoformat() if c.completed_at else None,
        }
        for c in cycles
    ]

