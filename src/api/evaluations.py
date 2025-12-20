"""Evaluation API endpoints."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from src.database.connection import get_db
from src.core.evaluation_manager import EvaluationManager
from src.providers.factory import ProviderType
from config.settings import settings

router = APIRouter(prefix="/evaluations", tags=["evaluations"])


class DatasetCreate(BaseModel):
    name: str
    description: Optional[str] = None
    test_cases: List[Dict[str, Any]]


class EvaluationRequest(BaseModel):
    prompt_version_id: int
    dataset_id: int
    dimensions: Optional[List[str]] = None
    provider_type: Optional[str] = None
    model: Optional[str] = None


@router.post("/datasets", status_code=status.HTTP_201_CREATED)
async def create_dataset(
    dataset_data: DatasetCreate,
    db: Session = Depends(get_db),
):
    """Create a new evaluation dataset."""
    manager = EvaluationManager(db)
    dataset = manager.create_dataset(
        name=dataset_data.name,
        description=dataset_data.description,
        test_cases=dataset_data.test_cases,
    )
    return {
        "id": dataset.id,
        "name": dataset.name,
        "description": dataset.description,
        "test_cases_count": len(dataset.test_cases),
        "created_at": dataset.created_at.isoformat(),
    }


@router.get("/datasets/{dataset_id}")
async def get_dataset(
    dataset_id: int,
    db: Session = Depends(get_db),
):
    """Get dataset by ID."""
    manager = EvaluationManager(db)
    dataset = manager.get_dataset(dataset_id)
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")
    
    return {
        "id": dataset.id,
        "name": dataset.name,
        "description": dataset.description,
        "test_cases": dataset.test_cases,
        "created_at": dataset.created_at.isoformat(),
    }


@router.post("", status_code=status.HTTP_201_CREATED)
async def run_evaluation(
    request: EvaluationRequest,
    db: Session = Depends(get_db),
):
    """Run an evaluation."""
    manager = EvaluationManager(db)
    
    # Convert provider type string to enum
    try:
        if request.provider_type:
            provider_type = ProviderType(request.provider_type.lower())
        else:
            # Use default provider from settings
            default_provider = settings.DEFAULT_PROVIDER.lower()
            provider_type = ProviderType.OPENAI if default_provider == "openai" else ProviderType.ANTHROPIC
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid provider type: {request.provider_type}")
    
    try:
        run = await manager.run_evaluation(
            prompt_version_id=request.prompt_version_id,
            dataset_id=request.dataset_id,
            dimensions=request.dimensions,
            provider_type=provider_type,
            model=request.model,
        )
        return {
            "id": run.id,
            "prompt_version_id": run.prompt_version_id,
            "dataset_id": run.dataset_id,
            "status": run.status,
            "started_at": run.started_at.isoformat() if run.started_at else None,
            "completed_at": run.completed_at.isoformat() if run.completed_at else None,
            "overall_score": float(run.overall_score) if run.overall_score else None,
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/{run_id}")
async def get_evaluation(
    run_id: int,
    db: Session = Depends(get_db),
):
    """Get evaluation run by ID."""
    manager = EvaluationManager(db)
    run = manager.get_evaluation_run(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Evaluation run not found")
    
    metrics = manager.get_evaluation_metrics(run_id)
    
    return {
        "id": run.id,
        "prompt_version_id": run.prompt_version_id,
        "dataset_id": run.dataset_id,
        "status": run.status,
        "started_at": run.started_at.isoformat() if run.started_at else None,
        "completed_at": run.completed_at.isoformat() if run.completed_at else None,
        "total_test_cases": run.total_test_cases,
        "passed_test_cases": run.passed_test_cases,
        "failed_test_cases": run.failed_test_cases,
        "overall_score": float(run.overall_score) if run.overall_score else None,
        "metrics": {
            m.dimension: float(m.score) for m in metrics
        },
    }


@router.get("/{run_id}/breakdown")
async def get_evaluation_breakdown(
    run_id: int,
    db: Session = Depends(get_db),
):
    """Get per-case breakdown of evaluation results."""
    manager = EvaluationManager(db)
    run = manager.get_evaluation_run(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Evaluation run not found")
    
    results = manager.get_evaluation_results(run_id)
    
    return {
        "run_id": run_id,
        "results": [
            {
                "test_case_id": r.test_case_id,
                "input_data": r.input_data,
                "expected_output": r.expected_output,
                "actual_output": r.actual_output,
                "scores": r.scores,
                "passed": r.passed,
                "error_message": r.error_message,
            }
            for r in results
        ],
    }


@router.get("/compare/{baseline_run_id}/{candidate_run_id}")
async def compare_evaluations(
    baseline_run_id: int,
    candidate_run_id: int,
    db: Session = Depends(get_db),
):
    """Compare two evaluation runs to identify improved and regressed cases."""
    manager = EvaluationManager(db)
    
    try:
        comparison = manager.compare_evaluation_runs(
            baseline_run_id=baseline_run_id,
            candidate_run_id=candidate_run_id,
        )
        return comparison
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/prompts/{prompt_id}")
async def get_prompt_evaluations(
    prompt_id: int,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    """Get all evaluations for a prompt."""
    from src.models.evaluation import EvaluationRun
    from src.models.prompt import PromptVersion
    
    # Get all versions for the prompt
    versions = db.query(PromptVersion).filter(PromptVersion.prompt_id == prompt_id).all()
    version_ids = [v.id for v in versions]
    
    if not version_ids:
        return []
    
    # Get evaluation runs for these versions
    runs = db.query(EvaluationRun).filter(
        EvaluationRun.prompt_version_id.in_(version_ids)
    ).order_by(EvaluationRun.created_at.desc()).offset(skip).limit(limit).all()
    
    return [
        {
            "id": r.id,
            "prompt_version_id": r.prompt_version_id,
            "dataset_id": r.dataset_id,
            "status": r.status,
            "overall_score": float(r.overall_score) if r.overall_score else None,
            "created_at": r.created_at.isoformat(),
        }
        for r in runs
    ]

