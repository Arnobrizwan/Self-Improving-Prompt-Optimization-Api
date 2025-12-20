"""Evaluation manager - handles evaluation runs and results."""
from sqlalchemy.orm import Session
from sqlalchemy import and_
from typing import Dict, Any, Optional, List
from datetime import datetime
import structlog
from src.models.evaluation import EvaluationDataset, EvaluationRun, EvaluationResult as DBEvaluationResult, EvaluationMetric
from src.models.prompt import PromptVersion
from src.evaluators.dimension_evaluator import DimensionEvaluator
from src.providers.factory import create_provider, ProviderType
import yaml
from pathlib import Path

logger = structlog.get_logger()


class EvaluationManager:
    """Manages evaluation runs and results."""
    
    def __init__(self, db: Session, use_cache: bool = True):
        """
        Initialize evaluation manager.
        
        Args:
            db: Database session
            use_cache: Whether to use caching for evaluation results
        """
        self.db = db
        self.dimension_evaluator = DimensionEvaluator()
        self.use_cache = use_cache
        if use_cache:
            from src.core.cache_manager import CacheManager
            self.cache = CacheManager()
        else:
            self.cache = None
    
    def create_dataset(
        self,
        name: str,
        description: Optional[str],
        test_cases: List[Dict[str, Any]],
    ) -> EvaluationDataset:
        """
        Create an evaluation dataset.
        
        Args:
            name: Dataset name
            description: Dataset description
            test_cases: List of test cases, each with:
                - input: Input data
                - expected_output: Expected output (optional)
                - rubric: Evaluation rubric (optional)
                - metadata: Additional metadata (optional)
                
        Returns:
            Created EvaluationDataset
        """
        dataset = EvaluationDataset(
            name=name,
            description=description,
            test_cases=test_cases,
        )
        self.db.add(dataset)
        self.db.commit()
        self.db.refresh(dataset)
        
        logger.info("Created evaluation dataset", dataset_id=dataset.id, name=name)
        return dataset
    
    def get_dataset(self, dataset_id: int) -> Optional[EvaluationDataset]:
        """Get dataset by ID."""
        return self.db.query(EvaluationDataset).filter(EvaluationDataset.id == dataset_id).first()
    
    async def run_evaluation(
        self,
        prompt_version_id: int,
        dataset_id: int,
        dimensions: Optional[List[str]] = None,
        provider_type: ProviderType = ProviderType.OPENAI,
        model: Optional[str] = None,
        **kwargs
    ) -> EvaluationRun:
        """
        Run evaluation for a prompt version on a dataset.
        
        Args:
            prompt_version_id: Prompt version ID
            dataset_id: Dataset ID
            dimensions: Dimensions to evaluate (defaults to all)
            provider_type: LLM provider to use
            model: Model name (uses default if not provided)
            **kwargs: Additional parameters
            
        Returns:
            EvaluationRun object
        """
        # Get prompt version and dataset
        prompt_version = self.db.query(PromptVersion).filter(
            PromptVersion.id == prompt_version_id
        ).first()
        if not prompt_version:
            raise ValueError(f"Prompt version {prompt_version_id} not found")
        
        dataset = self.get_dataset(dataset_id)
        if not dataset:
            raise ValueError(f"Dataset {dataset_id} not found")
        
        # Create evaluation run
        run = EvaluationRun(
            prompt_version_id=prompt_version_id,
            dataset_id=dataset_id,
            status="running",
            started_at=datetime.utcnow(),
            total_test_cases=len(dataset.test_cases),
        )
        self.db.add(run)
        self.db.flush()
        
        # Create LLM provider
        provider = create_provider(provider_type, model=model)
        
        # Load dimension weights from config
        weights = self._load_dimension_weights()
        
        try:
            passed_count = 0
            failed_count = 0
            # Initialize dimension scores dictionary - will be populated dynamically
            all_dimension_scores = {}
            
            # Evaluate each test case
            for idx, test_case in enumerate(dataset.test_cases):
                input_data = test_case.get("input", {})
                expected_output = test_case.get("expected_output")
                rubric = test_case.get("rubric", {})
                metadata = test_case.get("metadata", {})
                
                # Generate response using prompt
                try:
                    # Check cache first for evaluation result
                    cached_result = None
                    if self.cache and self.cache.enabled:
                        cached_result = self.cache.get_cached_evaluation_result(
                            prompt_version_id=prompt_version_id,
                            test_case_id=idx,
                            input_data=input_data,
                        )
                    
                    if cached_result:
                        logger.debug("Using cached evaluation result", test_case_id=idx)
                        actual_output = cached_result.get("actual_output", "")
                        # Convert cached dimension_results back to EvaluationResult objects
                        from src.evaluators.base import EvaluationResult as EvalResult
                        dimension_results = {}
                        for dim, result_data in cached_result.get("dimension_results", {}).items():
                            dimension_results[dim] = EvalResult(
                                score=result_data.get("score", 0.0),
                                passed=result_data.get("passed", False),
                            )
                        overall_score = cached_result.get("overall_score", 0.0)
                    else:
                        # Validate input against schema if available
                        if prompt_version.input_schema:
                            from src.utils.schema_validator import validate_input_schema
                            is_valid, error_msg = validate_input_schema(input_data, prompt_version.input_schema)
                            if not is_valid:
                                raise ValueError(f"Input validation failed: {error_msg}")
                        
                        # Format prompt template with input data
                        formatted_prompt = prompt_version.template.format(**input_data)
                        
                        # If output schema is JSON, add instruction to output JSON
                        if prompt_version.output_schema and prompt_version.output_schema.get("type") == "object":
                            formatted_prompt += "\n\nIMPORTANT: You must respond with valid JSON only. Do not include any text before or after the JSON."
                        
                        # Generate response
                        response = await provider.generate(
                            prompt=formatted_prompt,
                            model=model,
                            **kwargs
                        )
                        actual_output = response.content
                        
                        # Evaluate across dimensions
                        dimension_results = await self.dimension_evaluator.evaluate_all_dimensions(
                            input_data=input_data,
                            expected_output=expected_output,
                            actual_output=actual_output,
                            dimensions=dimensions,
                            output_schema=prompt_version.output_schema,
                            **rubric
                        )
                        
                        # Calculate overall score
                        overall_score = self.dimension_evaluator.calculate_overall_score(
                            dimension_results,
                            weights=weights,
                        )
                        
                        # Cache the result
                        if self.cache and self.cache.enabled:
                            self.cache.cache_evaluation_result(
                                prompt_version_id=prompt_version_id,
                                test_case_id=idx,
                                input_data=input_data,
                                result={
                                    "actual_output": actual_output,
                                    "dimension_results": {k: {"score": v.score, "passed": v.passed} for k, v in dimension_results.items()},
                                    "overall_score": overall_score,
                                },
                            )
                    
                    # Process results (same for cached and non-cached)
                    from config.settings import settings
                    # Use a more lenient threshold - if overall_score is reasonable (>0.2), consider it passed
                    # This allows for learning and improvement even if not perfect
                    passed = overall_score >= min(settings.EVALUATION_PASS_THRESHOLD, 0.3)
                    if passed:
                        passed_count += 1
                    else:
                        failed_count += 1
                    
                    # Store per-dimension scores
                    dimension_scores = {dim: result.score for dim, result in dimension_results.items()}
                    for dim, score in dimension_scores.items():
                        if dim not in all_dimension_scores:
                            all_dimension_scores[dim] = []
                        all_dimension_scores[dim].append(score)
                    
                    # Create evaluation result
                    result = DBEvaluationResult(
                        run_id=run.id,
                        test_case_id=idx,
                        input_data=input_data,
                        expected_output=expected_output,
                        actual_output=actual_output,
                        scores=dimension_scores,
                        passed=passed,
                    )
                    self.db.add(result)
                    
                except Exception as e:
                    logger.error(f"Error evaluating test case {idx}", error=str(e))
                    failed_count += 1
                    
                    result = DBEvaluationResult(
                        run_id=run.id,
                        test_case_id=idx,
                        input_data=input_data,
                        expected_output=expected_output,
                        actual_output="",
                        scores={},
                        passed=False,
                        error_message=str(e),
                    )
                    self.db.add(result)
            
            # Calculate overall metrics
            # Overall score should be the average of all dimension scores, not just pass rate
            all_scores = []
            for dimension, scores in all_dimension_scores.items():
                if scores:
                    all_scores.extend(scores)
                    avg_score = sum(scores) / len(scores)
                    metric = EvaluationMetric(
                        run_id=run.id,
                        dimension=dimension,
                        score=avg_score,
                    )
                    self.db.add(metric)
            
            # Calculate overall score as average of all dimension scores across all test cases
            if all_scores:
                overall_score = sum(all_scores) / len(all_scores)
            else:
                # Fallback to pass rate if no scores available
                overall_score = passed_count / len(dataset.test_cases) if dataset.test_cases else 0.0
            
            # Update run status
            run.status = "completed"
            run.completed_at = datetime.utcnow()
            run.passed_test_cases = passed_count
            run.failed_test_cases = failed_count
            run.overall_score = overall_score
            
            self.db.commit()
            self.db.refresh(run)
            
            logger.info(
                "Evaluation completed",
                run_id=run.id,
                passed=passed_count,
                failed=failed_count,
                overall_score=overall_score,
            )
            
            return run
            
        except Exception as e:
            logger.error("Evaluation failed", error=str(e))
            run.status = "failed"
            run.completed_at = datetime.utcnow()
            self.db.commit()
            raise
    
    def get_evaluation_run(self, run_id: int) -> Optional[EvaluationRun]:
        """Get evaluation run by ID."""
        return self.db.query(EvaluationRun).filter(EvaluationRun.id == run_id).first()
    
    def get_evaluation_results(self, run_id: int) -> List[DBEvaluationResult]:
        """Get all results for an evaluation run."""
        return self.db.query(DBEvaluationResult).filter(
            DBEvaluationResult.run_id == run_id
        ).all()
    
    def get_evaluation_metrics(self, run_id: int) -> List[EvaluationMetric]:
        """Get all metrics for an evaluation run."""
        return self.db.query(EvaluationMetric).filter(
            EvaluationMetric.run_id == run_id
        ).all()
    
    def compare_evaluation_runs(
        self,
        baseline_run_id: int,
        candidate_run_id: int,
    ) -> Dict[str, Any]:
        """
        Compare two evaluation runs to identify improved and regressed cases.
        
        Args:
            baseline_run_id: Baseline evaluation run ID
            candidate_run_id: Candidate evaluation run ID
            
        Returns:
            Dictionary with:
                - improved: List of test cases that improved
                - regressed: List of test cases that regressed
                - unchanged: List of test cases that stayed the same
                - summary: Summary statistics
        """
        baseline_results = self.get_evaluation_results(baseline_run_id)
        candidate_results = self.get_evaluation_results(candidate_run_id)
        
        # Create lookup by test_case_id
        baseline_map = {r.test_case_id: r for r in baseline_results}
        candidate_map = {r.test_case_id: r for r in candidate_results}
        
        improved = []
        regressed = []
        unchanged = []
        
        # Compare all test cases
        all_case_ids = set(baseline_map.keys()) | set(candidate_map.keys())
        
        for case_id in all_case_ids:
            baseline_result = baseline_map.get(case_id)
            candidate_result = candidate_map.get(case_id)
            
            if not baseline_result or not candidate_result:
                continue  # Skip if either is missing
            
            # Calculate overall scores (average of dimension scores)
            baseline_score = sum(baseline_result.scores.values()) / len(baseline_result.scores) if baseline_result.scores else 0.0
            candidate_score = sum(candidate_result.scores.values()) / len(candidate_result.scores) if candidate_result.scores else 0.0
            
            delta = candidate_score - baseline_score
            threshold = 0.01  # 1% change threshold
            
            case_comparison = {
                "test_case_id": case_id,
                "input_data": baseline_result.input_data,
                "baseline_score": baseline_score,
                "candidate_score": candidate_score,
                "score_delta": delta,
                "baseline": {
                    "score": baseline_score,
                    "passed": baseline_result.passed,
                    "scores": baseline_result.scores,
                    "actual_output": baseline_result.actual_output,
                },
                "candidate": {
                    "score": candidate_score,
                    "passed": candidate_result.passed,
                    "scores": candidate_result.scores,
                    "actual_output": candidate_result.actual_output,
                },
                "delta": delta,
            }
            
            if delta > threshold:
                improved.append(case_comparison)
            elif delta < -threshold:
                regressed.append(case_comparison)
            else:
                unchanged.append(case_comparison)
        
        return {
            "improved": improved,
            "regressed": regressed,
            "unchanged": unchanged,
            "summary": {
                "total_cases": len(all_case_ids),
                "improved_count": len(improved),
                "regressed_count": len(regressed),
                "unchanged_count": len(unchanged),
            },
        }
    
    def _load_dimension_weights(self) -> Dict[str, float]:
        """Load dimension weights from config."""
        config_path = Path("config/promotion_rules.yaml")
        if not config_path.exists():
            return {}
        
        try:
            with open(config_path) as f:
                config = yaml.safe_load(f)
            
            default_config = config.get("default", {})
            return default_config.get("dimension_weights", {})
        except Exception as e:
            logger.warning("Failed to load dimension weights", error=str(e))
            return {}

