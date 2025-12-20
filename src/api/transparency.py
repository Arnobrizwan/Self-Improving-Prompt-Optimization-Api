"""Transparency API endpoints."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Dict, Any, Optional
from src.database.connection import get_db
from src.core.prompt_manager import PromptManager
from src.core.evaluation_manager import EvaluationManager
from src.utils.explainer import generate_explanation
from config.settings import settings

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
    detailed: bool = False,
    db: Session = Depends(get_db),
):
    """
    Get regression reports for a prompt with detailed diagnosis.
    
    Args:
        prompt_id: Prompt ID
        detailed: If True, include detailed test case analysis
    """
    manager = PromptManager(db)
    eval_manager = EvaluationManager(db)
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
                regression_info = {
                    "from_version": previous.version,
                    "to_version": current.version,
                    "score_drop": previous_score - current_score,
                    "previous_score": previous_score,
                    "current_score": current_score,
                    "severity": "critical" if (previous_score - current_score) > 0.2 else "moderate" if (previous_score - current_score) > 0.1 else "minor",
                }
                
                # Add detailed diagnosis if requested
                if detailed:
                    comparison = eval_manager.compare_evaluation_runs(
                        baseline_run_id=previous_run.id,
                        candidate_run_id=current_run.id,
                    )
                    
                    # Get failed test cases
                    from src.models.evaluation import EvaluationResult
                    failed_cases = db.query(EvaluationResult).filter(
                        EvaluationResult.run_id == current_run.id,
                        EvaluationResult.passed == False
                    ).all()
                    
                    regression_info["detailed_analysis"] = {
                        "regressed_test_cases": len(comparison.get("regressed", [])),
                        "improved_test_cases": len(comparison.get("improved", [])),
                        "failed_test_cases": len(failed_cases),
                        "regressed_case_details": [
                            {
                                "test_case_id": case.get("test_case_id"),
                                "score_drop": case.get("score_delta", 0),
                                "previous_score": case.get("baseline_score", 0),
                                "current_score": case.get("candidate_score", 0),
                            }
                            for case in comparison.get("regressed", [])[:settings.DEFAULT_TOP_RESULTS]
                        ],
                        "failure_reasons": [
                            {
                                "test_case_id": result.test_case_id,
                                "error_message": result.error_message,
                                "dimension_scores": result.dimension_scores if hasattr(result, 'dimension_scores') else {},
                            }
                            for result in failed_cases[:settings.DEFAULT_TOP_RESULTS]
                        ],
                    }
                
                regressions.append(regression_info)
    
    return {
        "prompt_id": prompt_id,
        "regressions": regressions,
        "total_regressions": len(regressions),
    }


@router.get("/prompts/{prompt_id}/audit-trail")
async def get_audit_trail(
    prompt_id: int,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    """
    Get comprehensive audit trail of all changes to a prompt.
    
    Includes all version changes, promotions, rollbacks, and evaluations.
    """
    manager = PromptManager(db)
    versions = manager.list_versions(prompt_id, limit=limit)
    
    audit_entries = []
    for version in versions:
        # Get lineage information
        from src.models.prompt import PromptLineage
        lineage_entries = db.query(PromptLineage).filter(
            (PromptLineage.parent_version_id == version.id) | 
            (PromptLineage.child_version_id == version.id)
        ).all()
        
        # Get evaluation runs
        from src.models.evaluation import EvaluationRun
        eval_runs = db.query(EvaluationRun).filter(
            EvaluationRun.prompt_version_id == version.id
        ).order_by(EvaluationRun.created_at.desc()).limit(5).all()
        
        # Get improvement cycles
        from src.models.improvement import ImprovementCycle
        improvement_cycles = db.query(ImprovementCycle).filter(
            ImprovementCycle.prompt_id == prompt_id,
            (ImprovementCycle.baseline_version_id == version.id) |
            (ImprovementCycle.candidate_version_id == version.id)
        ).all()
        
        entry = {
            "version": version.version,
            "status": version.status,
            "created_at": version.created_at.isoformat(),
            "created_by": version.created_by,
            "promotion_reason": version.promotion_reason,
            "parent_version_id": version.parent_version_id,
            "lineage_relationships": [
                {
                    "type": lin.relationship_type,
                    "related_version_id": lin.child_version_id if lin.parent_version_id == version.id else lin.parent_version_id,
                    "created_at": lin.created_at.isoformat(),
                }
                for lin in lineage_entries
            ],
            "evaluation_runs": [
                {
                    "run_id": run.id,
                    "status": run.status,
                    "overall_score": float(run.overall_score) if run.overall_score else None,
                    "created_at": run.created_at.isoformat(),
                    "completed_at": run.completed_at.isoformat() if run.completed_at else None,
                }
                for run in eval_runs
            ],
            "improvement_cycles": [
                {
                    "cycle_id": cycle.id,
                    "promotion_decision": cycle.promotion_decision,
                    "promotion_reason": cycle.promotion_reason,
                    "created_at": cycle.created_at.isoformat(),
                }
                for cycle in improvement_cycles
            ],
        }
        audit_entries.append(entry)
    
    return {
        "prompt_id": prompt_id,
        "audit_trail": audit_entries,
        "total_entries": len(audit_entries),
    }


@router.get("/prompts/{prompt_id}/change-impact/{version1}/{version2}")
async def get_change_impact(
    prompt_id: int,
    version1: str,
    version2: str,
    db: Session = Depends(get_db),
):
    """
    Analyze the impact of changes between two versions.
    
    Shows which test cases were affected, improved, or regressed.
    """
    manager = PromptManager(db)
    eval_manager = EvaluationManager(db)
    
    v1 = manager.get_version(prompt_id, version1)
    v2 = manager.get_version(prompt_id, version2)
    
    if not v1 or not v2:
        raise HTTPException(status_code=404, detail="One or both versions not found")
    
    # Get latest evaluation runs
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
    
    # Compare runs
    comparison = eval_manager.compare_evaluation_runs(
        baseline_run_id=run1.id,
        candidate_run_id=run2.id,
    )
    
    # Get diff
    diff = manager.get_diff(prompt_id, version1, version2)
    
    # Get metrics delta
    metrics1 = {m.dimension: float(m.score) for m in run1.metrics}
    metrics2 = {m.dimension: float(m.score) for m in run2.metrics}
    
    return {
        "version1": version1,
        "version2": version2,
        "diff_stats": diff.get("stats", {}),
        "metrics_comparison": {
            dim: {
                "baseline": metrics1.get(dim, 0.0),
                "candidate": metrics2.get(dim, 0.0),
                "delta": metrics2.get(dim, 0.0) - metrics1.get(dim, 0.0),
            }
            for dim in set(metrics1.keys()) | set(metrics2.keys())
        },
        "test_case_impact": {
            "improved": len(comparison.get("improved", [])),
            "regressed": len(comparison.get("regressed", [])),
            "unchanged": len(comparison.get("unchanged", [])),
            "improved_cases": comparison.get("improved", [])[:settings.DEFAULT_TOP_COMPARISON_RESULTS],
            "regressed_cases": comparison.get("regressed", [])[:settings.DEFAULT_TOP_COMPARISON_RESULTS],
        },
        "summary": comparison.get("summary", {}),
    }

