"""Transparency API endpoints."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Dict, Any
from src.database.connection import get_db
from src.core.prompt_manager import PromptManager
from src.core.evaluation_manager import EvaluationManager
from src.utils.explainer import generate_explanation

router = APIRouter(prefix="/transparency", tags=["transparency"])


@router.get("/prompts/{prompt_id}/changelog")
async def get_changelog(
    prompt_id: int,
    db: Session = Depends(get_db),
):
    """Get changelog for a prompt."""
    manager = PromptManager(db)
    versions = manager.list_versions(prompt_id, limit=1000)
    
    changelog = []
    for version in versions:
        changelog.append({
            "version": version.version,
            "status": version.status,
            "promotion_reason": version.promotion_reason,
            "created_at": version.created_at.isoformat(),
            "created_by": version.created_by,
        })
    
    return {"prompt_id": prompt_id, "changelog": changelog}


@router.get("/prompts/{prompt_id}/metrics/delta")
async def get_metrics_delta(
    prompt_id: int,
    version1: str,
    version2: str,
    db: Session = Depends(get_db),
):
    """Get metric comparison between two versions."""
    manager = PromptManager(db)
    eval_manager = EvaluationManager(db)
    
    # Get versions
    v1 = manager.get_version(prompt_id, version1)
    v2 = manager.get_version(prompt_id, version2)
    
    if not v1 or not v2:
        raise HTTPException(status_code=404, detail="One or both versions not found")
    
    # Get latest evaluation runs for each version
    from src.models.evaluation import EvaluationRun
    
    run1 = db.query(EvaluationRun).filter(
        EvaluationRun.prompt_version_id == v1.id,
        EvaluationRun.status == "completed",
    ).order_by(EvaluationRun.completed_at.desc()).first()
    
    run2 = db.query(EvaluationRun).filter(
        EvaluationRun.prompt_version_id == v2.id,
        EvaluationRun.status == "completed",
    ).order_by(EvaluationRun.completed_at.desc()).first()
    
    if not run1 or not run2:
        raise HTTPException(status_code=404, detail="Evaluation runs not found for one or both versions")
    
    # Get metrics
    metrics1 = {m.dimension: float(m.score) for m in run1.metrics}
    metrics2 = {m.dimension: float(m.score) for m in run2.metrics}
    
    # Calculate deltas
    all_dims = set(metrics1.keys()) | set(metrics2.keys())
    deltas = {}
    for dim in all_dims:
        score1 = metrics1.get(dim, 0.0)
        score2 = metrics2.get(dim, 0.0)
        deltas[dim] = {
            "baseline": score1,
            "candidate": score2,
            "delta": score2 - score1,
            "improvement": score2 > score1,
        }
    
    return {
        "version1": version1,
        "version2": version2,
        "deltas": deltas,
        "overall_delta": {
            "baseline": float(run1.overall_score) if run1.overall_score else 0.0,
            "candidate": float(run2.overall_score) if run2.overall_score else 0.0,
            "delta": (float(run2.overall_score) if run2.overall_score else 0.0) -
                     (float(run1.overall_score) if run1.overall_score else 0.0),
        },
    }


@router.get("/prompts/{prompt_id}/explanation/{version}")
async def get_explanation(
    prompt_id: int,
    version: str,
    db: Session = Depends(get_db),
):
    """Get natural language explanation for a version promotion."""
    manager = PromptManager(db)
    version_obj = manager.get_version(prompt_id, version)
    
    if not version_obj:
        raise HTTPException(status_code=404, detail="Version not found")
    
    # Generate explanation
    explanation = await generate_explanation(version_obj, db)
    
    return {
        "version": version,
        "explanation": explanation,
    }


@router.get("/prompts/{prompt_id}/regressions")
async def get_regressions(
    prompt_id: int,
    db: Session = Depends(get_db),
):
    """Get regression reports for a prompt."""
    manager = PromptManager(db)
    versions = manager.list_versions(prompt_id, limit=100)
    
    regressions = []
    for i in range(len(versions) - 1):
        current = versions[i]
        previous = versions[i + 1]
        
        # Get evaluation runs
        from src.models.evaluation import EvaluationRun
        
        current_run = db.query(EvaluationRun).filter(
            EvaluationRun.prompt_version_id == current.id,
            EvaluationRun.status == "completed",
        ).order_by(EvaluationRun.completed_at.desc()).first()
        
        previous_run = db.query(EvaluationRun).filter(
            EvaluationRun.prompt_version_id == previous.id,
            EvaluationRun.status == "completed",
        ).order_by(EvaluationRun.completed_at.desc()).first()
        
        if current_run and previous_run:
            current_score = float(current_run.overall_score) if current_run.overall_score else 0.0
            previous_score = float(previous_run.overall_score) if previous_run.overall_score else 0.0
            
            if current_score < previous_score:
                regressions.append({
                    "from_version": previous.version,
                    "to_version": current.version,
                    "score_drop": previous_score - current_score,
                    "previous_score": previous_score,
                    "current_score": current_score,
                })
    
    return {
        "prompt_id": prompt_id,
        "regressions": regressions,
    }

