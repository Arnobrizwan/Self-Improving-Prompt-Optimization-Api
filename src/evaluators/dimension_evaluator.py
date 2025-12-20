"""Multi-dimensional evaluator."""
from typing import Dict, Any, Optional, List
from .base import Evaluator, EvaluationResult
from .deterministic import JSONSchemaEvaluator, ConstraintEvaluator
from .llm_judge import LLMJudge
import structlog

logger = structlog.get_logger()


class DimensionEvaluator:
    """Evaluates outputs across multiple dimensions."""
    
    def __init__(self):
        """Initialize dimension evaluator."""
        self.evaluators = {
            "correctness": LLMJudge(dimension="correctness"),
            "format_adherence": JSONSchemaEvaluator(),
            "verbosity": LLMJudge(dimension="verbosity"),
            "safety": LLMJudge(dimension="safety"),
            "consistency": self._create_consistency_evaluator(),
        }
    
    def _create_consistency_evaluator(self) -> Evaluator:
        """Create consistency evaluator (placeholder - would need multiple runs)."""
        # Consistency requires multiple runs, so this is a placeholder
        return ConstraintEvaluator()
    
    async def evaluate_all_dimensions(
        self,
        input_data: Dict[str, Any],
        expected_output: Optional[Dict[str, Any]],
        actual_output: str,
        dimensions: Optional[List[str]] = None,
        output_schema: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> Dict[str, EvaluationResult]:
        """
        Evaluate output across all specified dimensions.
        
        Args:
            input_data: Input data
            expected_output: Expected output
            actual_output: Actual output to evaluate
            dimensions: List of dimensions to evaluate (defaults to all)
            output_schema: JSON Schema for format validation
            **kwargs: Additional parameters
            
        Returns:
            Dictionary mapping dimension names to EvaluationResult
        """
        dimensions = dimensions or list(self.evaluators.keys())
        results = {}
        
        for dimension in dimensions:
            if dimension not in self.evaluators:
                logger.warning(f"Unknown dimension: {dimension}")
                continue
            
            evaluator = self.evaluators[dimension]
            
            # Prepare dimension-specific parameters
            eval_kwargs = kwargs.copy()
            if dimension == "format_adherence" and output_schema:
                eval_kwargs["schema"] = output_schema
            
            try:
                result = await evaluator.evaluate(
                    input_data=input_data,
                    expected_output=expected_output,
                    actual_output=actual_output,
                    **eval_kwargs
                )
                results[dimension] = result
            except Exception as e:
                logger.error(f"Error evaluating dimension {dimension}", error=str(e))
                results[dimension] = EvaluationResult(
                    score=0.0,
                    passed=False,
                    reason=f"Evaluation error: {str(e)}",
                )
        
        return results
    
    def calculate_overall_score(
        self,
        dimension_scores: Dict[str, EvaluationResult],
        weights: Optional[Dict[str, float]] = None,
    ) -> float:
        """
        Calculate overall score from dimension scores.
        
        Args:
            dimension_scores: Dictionary of dimension -> EvaluationResult
            weights: Weights for each dimension (defaults to equal weights)
            
        Returns:
            Overall score (0.0 to 1.0)
        """
        if not dimension_scores:
            return 0.0
        
        # Default weights (equal)
        if weights is None:
            weights = {dim: 1.0 / len(dimension_scores) for dim in dimension_scores.keys()}
        
        # Normalize weights
        total_weight = sum(weights.values())
        if total_weight == 0:
            return 0.0
        
        normalized_weights = {k: v / total_weight for k, v in weights.items()}
        
        # Calculate weighted average
        overall_score = sum(
            dimension_scores[dim].score * normalized_weights.get(dim, 0.0)
            for dim in dimension_scores.keys()
        )
        
        return max(0.0, min(1.0, overall_score))

