"""Improvement manager - orchestrates the self-improvement loop."""
from sqlalchemy.orm import Session
from typing import Dict, Any, Optional
from datetime import datetime
import structlog
import semantic_version
from src.models.prompt import Prompt, PromptVersion
from src.models.evaluation import EvaluationRun
from src.models.improvement import ImprovementCycle
from src.core.prompt_manager import PromptManager
from src.core.evaluation_manager import EvaluationManager
from src.core.promotion_manager import PromotionManager
from src.analyzers.failure_analyzer import FailureAnalyzer
from src.generators.prompt_generator import PromptGenerator
from src.providers.factory import ProviderType

logger = structlog.get_logger()


class ImprovementManager:
    """Manages the self-improvement loop."""
    
    def __init__(self, db: Session):
        """
        Initialize improvement manager.
        
        Args:
            db: Database session
        """
        self.db = db
        self.prompt_manager = PromptManager(db)
        self.evaluation_manager = EvaluationManager(db)
        self.promotion_manager = PromotionManager()
        self.failure_analyzer = FailureAnalyzer()
        self.prompt_generator = PromptGenerator()
    
    async def run_improvement_cycle(
        self,
        prompt_id: int,
        dataset_id: int,
        created_by: Optional[str] = None,
    ) -> ImprovementCycle:
        """
        Run a complete improvement cycle.
        
        Args:
            prompt_id: Prompt ID to improve
            dataset_id: Dataset to use for evaluation
            created_by: User who initiated the cycle
            
        Returns:
            ImprovementCycle object
        """
        # Get current active version
        prompt = self.prompt_manager.get_prompt(prompt_id)
        if not prompt:
            raise ValueError(f"Prompt {prompt_id} not found")
        
        baseline_version = self.prompt_manager.get_current_version(prompt_id)
        if not baseline_version:
            raise ValueError(f"No active version found for prompt {prompt_id}")
        
        # Create improvement cycle
        cycle = ImprovementCycle(
            prompt_id=prompt_id,
            status="analyzing",
            baseline_version_id=baseline_version.id,
            created_by=created_by,
        )
        self.db.add(cycle)
        self.db.flush()
        
        try:
            # Step 1: Get latest evaluation results
            logger.info("Step 1: Getting evaluation results", cycle_id=cycle.id)
            latest_run = self._get_latest_evaluation_run(prompt_id, dataset_id, baseline_version.id)
            if not latest_run:
                raise ValueError("No evaluation run found. Run evaluation first.")
            
            # Step 2: Analyze failures
            logger.info("Step 2: Analyzing failures", cycle_id=cycle.id)
            failed_results = [
                r for r in latest_run.results
                if not r.passed
            ]
            
            # Even if no failures, we can still try to improve by analyzing low-scoring cases
            # Only skip if all cases have perfect scores (1.0)
            all_results = latest_run.results if hasattr(latest_run, 'results') else []
            if all_results:
                # Get results from database if not in relationship
                from src.models.evaluation import EvaluationResult
                all_results = self.db.query(EvaluationResult).filter(
                    EvaluationResult.run_id == latest_run.id
                ).all()
            
            # Check if there are any low-scoring cases (score < 0.8) even if they passed
            low_scoring_results = []
            if all_results:
                for r in all_results:
                    # Calculate average score from dimension scores
                    if r.scores:
                        avg_score = sum(r.scores.values()) / len(r.scores) if r.scores else 0.0
                        if avg_score < 0.8:  # Threshold for "could be better"
                            low_scoring_results.append(r)
            
            # Use failed results if available, otherwise use low-scoring results
            results_to_analyze = failed_results if failed_results else low_scoring_results
            
            if not results_to_analyze:
                # Only reject if truly perfect (all scores >= 0.8)
                cycle.status = "completed"
                cycle.promotion_decision = "rejected"
                cycle.promotion_reason = "No failures or low-scoring cases to analyze - prompt is already performing well"
                cycle.completed_at = datetime.utcnow()
                self.db.commit()
                return cycle
            
            analysis_result = await self.failure_analyzer.analyze_failures(
                latest_run,
                results_to_analyze,
            )
            cycle.analysis_result_json = analysis_result
            cycle.status = "generating"
            self.db.commit()
            
            # Step 3: Generate candidate prompt
            logger.info("Step 3: Generating candidate prompt", cycle_id=cycle.id)
            generation_result = await self.prompt_generator.generate_candidate(
                baseline_version,
                analysis_result,
            )
            cycle.generation_rationale = generation_result.get("rationale")
            cycle.status = "evaluating"
            self.db.commit()
            
            # Step 4: Create candidate version
            # Generate a unique version number by incrementing from baseline
            try:
                next_version = baseline_version.get_next_version("patch")
            except Exception:
                # Fallback: use timestamp-based version if semantic versioning fails
                import time
                next_version = f"1.0.{int(time.time()) % 10000}"
            
            # Ensure version doesn't already exist - if it does, try next patch version
            existing_version = self.prompt_manager.get_version(prompt_id, next_version)
            if existing_version:
                # Try incrementing patch version multiple times until we find a free one
                base_version = semantic_version.Version(next_version)
                for i in range(1, 100):  # Try up to 100 patch increments
                    try:
                        candidate_version_str = f"{base_version.major}.{base_version.minor}.{base_version.patch + i}"
                        if not self.prompt_manager.get_version(prompt_id, candidate_version_str):
                            next_version = candidate_version_str
                            break
                    except Exception:
                        # If version parsing fails, use timestamp
                        import time
                        next_version = f"1.0.{int(time.time()) % 10000}"
                        break
            
            candidate_version = self.prompt_manager.create_version(
                prompt_id=prompt_id,
                template=generation_result["template"],
                version=next_version,
                status="experimental",
                parent_version_id=baseline_version.id,
                promotion_reason=generation_result.get("rationale"),
                created_by=created_by,
            )
            cycle.candidate_version_id = candidate_version.id
            self.db.commit()
            
            # Step 5: Run A/B evaluation
            logger.info("Step 5: Running A/B evaluation", cycle_id=cycle.id)
            # Ensure we have a baseline run - if latest_run is None or old, run new evaluation
            if not latest_run:
                logger.info("No baseline evaluation found, running new evaluation", cycle_id=cycle.id)
                baseline_run = await self.evaluation_manager.run_evaluation(
                    prompt_version_id=baseline_version.id,
                    dataset_id=dataset_id,
                )
            else:
                baseline_run = latest_run
            
            candidate_run = await self.evaluation_manager.run_evaluation(
                prompt_version_id=candidate_version.id,
                dataset_id=dataset_id,
            )
            
            # Step 6: Make promotion decision
            logger.info("Step 6: Making promotion decision", cycle_id=cycle.id)
            promotion_result = self.promotion_manager.should_promote(
                baseline_run=baseline_run,
                candidate_run=candidate_run,
                baseline_version=baseline_version,
                candidate_version=candidate_version,
            )
            
            cycle.evaluation_result_json = promotion_result
            cycle.promotion_decision = "promoted" if promotion_result["should_promote"] else "rejected"
            cycle.promotion_reason = promotion_result["reason"]
            cycle.status = "completed"
            cycle.completed_at = datetime.utcnow()
            
            # Step 7: Promote if approved
            if promotion_result["should_promote"]:
                logger.info("Promoting candidate version", cycle_id=cycle.id)
                self.prompt_manager.promote_version(
                    prompt_id=prompt_id,
                    version=candidate_version.version,
                    reason=promotion_result["reason"],
                )
            
            self.db.commit()
            self.db.refresh(cycle)
            
            logger.info("Improvement cycle completed", cycle_id=cycle.id, decision=cycle.promotion_decision)
            return cycle
            
        except Exception as e:
            logger.error("Improvement cycle failed", cycle_id=cycle.id, error=str(e))
            cycle.status = "failed"
            cycle.completed_at = datetime.utcnow()
            cycle.promotion_reason = f"Cycle failed: {str(e)}"
            self.db.commit()
            raise
    
    def _get_latest_evaluation_run(
        self,
        prompt_id: int,
        dataset_id: int,
        prompt_version_id: int,
    ) -> Optional[EvaluationRun]:
        """Get the latest evaluation run for a prompt version."""
        from src.models.evaluation import EvaluationRun
        
        return self.db.query(EvaluationRun).filter(
            EvaluationRun.prompt_version_id == prompt_version_id,
            EvaluationRun.dataset_id == dataset_id,
            EvaluationRun.status == "completed",
        ).order_by(EvaluationRun.completed_at.desc()).first()
    
    def get_improvement_cycle(self, cycle_id: int) -> Optional[ImprovementCycle]:
        """Get improvement cycle by ID."""
        return self.db.query(ImprovementCycle).filter(
            ImprovementCycle.id == cycle_id
        ).first()
    
    def list_improvement_cycles(
        self,
        prompt_id: Optional[int] = None,
        skip: int = 0,
        limit: int = 100,
    ) -> list:
        """List improvement cycles."""
        query = self.db.query(ImprovementCycle)
        if prompt_id:
            query = query.filter(ImprovementCycle.prompt_id == prompt_id)
        return query.order_by(ImprovementCycle.started_at.desc()).offset(skip).limit(limit).all()

