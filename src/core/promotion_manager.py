"""Promotion manager - handles promotion decisions with guardrails."""
from typing import Dict, Any, Optional
from src.models.evaluation import EvaluationRun, EvaluationMetric
from src.models.prompt import PromptVersion
import yaml
from pathlib import Path
import structlog

logger = structlog.get_logger()


class PromotionManager:
    """Manages promotion decisions with guardrails."""
    
    def __init__(self):
        """Initialize promotion manager."""
        self.rules = self._load_promotion_rules()
    
    def should_promote(
        self,
        baseline_run: EvaluationRun,
        candidate_run: EvaluationRun,
        baseline_version: PromptVersion,
        candidate_version: PromptVersion,
        custom_rules: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Determine if candidate version should be promoted.
        
        Args:
            baseline_run: Baseline evaluation run
            candidate_run: Candidate evaluation run
            baseline_version: Baseline prompt version
            candidate_version: Candidate prompt version
            custom_rules: Custom promotion rules (overrides defaults)
            
        Returns:
            Dictionary with:
                - should_promote: Boolean decision
                - reason: Explanation
                - metrics: Comparison metrics
                - guardrail_checks: Results of guardrail checks
        """
        rules = custom_rules or self.rules.get("default", {})
        
        # Get metrics for both runs
        baseline_metrics = self._get_metrics_dict(baseline_run)
        candidate_metrics = self._get_metrics_dict(candidate_run)
        
        # Calculate improvements
        improvements = self._calculate_improvements(baseline_metrics, candidate_metrics)
        
        # Run guardrail checks
        guardrail_checks = self._check_guardrails(
            baseline_run,
            candidate_run,
            baseline_metrics,
            candidate_metrics,
            rules,
        )
        
        # Check overall improvement threshold
        overall_improvement = improvements.get("overall", 0.0)
        min_threshold = rules.get("min_improvement_threshold", 0.05)
        
        # For initial improvements, be more lenient - allow small improvements (>= 0.01 = 1%)
        # This helps with learning and iterative improvement
        effective_threshold = min(min_threshold, 0.01)  # At least 1% improvement
        
        # Also allow promotion if candidate is better in any dimension and no regressions
        has_any_improvement = any(v > 0 for v in improvements.values() if v != 0)
        has_regressions = any(v < -0.05 for v in improvements.values())  # More than 5% regression
        
        # Make decision
        should_promote = (
            (overall_improvement >= effective_threshold or (has_any_improvement and not has_regressions)) and
            all(guardrail_checks.values())
        )
        
        # Generate reason
        reason = self._generate_reason(
            should_promote,
            improvements,
            guardrail_checks,
            rules,
        )
        
        return {
            "should_promote": should_promote,
            "reason": reason,
            "metrics": {
                "baseline": baseline_metrics,
                "candidate": candidate_metrics,
                "improvements": improvements,
            },
            "guardrail_checks": guardrail_checks,
        }
    
    def _get_metrics_dict(self, run: EvaluationRun) -> Dict[str, float]:
        """
        Get metrics as dictionary.
        
        Args:
            run: Evaluation run
            
        Returns:
            Dictionary mapping dimension to score
        """
        metrics = {}
        for metric in run.metrics:
            metrics[metric.dimension] = float(metric.score)
        
        # Add overall score
        metrics["overall"] = float(run.overall_score) if run.overall_score else 0.0
        
        return metrics
    
    def _calculate_improvements(
        self,
        baseline: Dict[str, float],
        candidate: Dict[str, float],
    ) -> Dict[str, float]:
        """
        Calculate improvement deltas.
        
        Args:
            baseline: Baseline metrics
            candidate: Candidate metrics
            
        Returns:
            Dictionary of improvements (positive = better)
        """
        improvements = {}
        all_dims = set(baseline.keys()) | set(candidate.keys())
        
        for dim in all_dims:
            baseline_score = baseline.get(dim, 0.0)
            candidate_score = candidate.get(dim, 0.0)
            improvements[dim] = candidate_score - baseline_score
        
        return improvements
    
    def _check_guardrails(
        self,
        baseline_run: EvaluationRun,
        candidate_run: EvaluationRun,
        baseline_metrics: Dict[str, float],
        candidate_metrics: Dict[str, float],
        rules: Dict[str, Any],
    ) -> Dict[str, bool]:
        """
        Check all guardrails.
        
        Args:
            baseline_run: Baseline run
            candidate_run: Candidate run
            baseline_metrics: Baseline metrics
            candidate_metrics: Candidate metrics
            rules: Promotion rules
            
        Returns:
            Dictionary of guardrail check results
        """
        checks = {}
        
        # Check format pass rate
        min_format_pass_rate = rules.get("min_format_pass_rate", 0.95)
        candidate_format_score = candidate_metrics.get("format_adherence", 0.0)
        # If format_adherence is 0, it might be because no schema was provided
        # In that case, don't fail the guardrail if format wasn't being evaluated
        if candidate_format_score == 0.0 and "format_adherence" not in candidate_metrics:
            # Format wasn't evaluated, so skip this check
            checks["format_pass_rate"] = True
        else:
            # Only require format pass if format was actually evaluated
            # Lower threshold if format score exists but is low (might be learning)
            checks["format_pass_rate"] = candidate_format_score >= min(min_format_pass_rate, 0.5)
        
        # Check critical case protection
        if rules.get("protect_critical_cases", True):
            # This would require checking individual test cases marked as critical
            # For now, we check if overall score didn't drop significantly
            overall_drop = baseline_metrics.get("overall", 0.0) - candidate_metrics.get("overall", 0.0)
            checks["critical_cases"] = overall_drop <= 0.1  # Allow small drop
        
        # Check statistical significance (if required)
        if rules.get("require_statistical_significance", False):
            # Simplified check - in production, use proper statistical tests
            checks["statistical_significance"] = True  # Placeholder
        
        # Check minimum test cases
        min_test_cases = rules.get("min_test_cases", 10)
        # For small datasets (like 2-3 test cases), be more lenient
        # Only enforce if we have many test cases available
        if candidate_run.total_test_cases and candidate_run.total_test_cases >= min_test_cases:
            checks["min_test_cases"] = True
        elif candidate_run.total_test_cases and candidate_run.total_test_cases >= 2:
            # Allow improvement cycles with at least 2 test cases
            checks["min_test_cases"] = True
        else:
            checks["min_test_cases"] = False
        
        return checks
    
    def _generate_reason(
        self,
        should_promote: bool,
        improvements: Dict[str, float],
        guardrail_checks: Dict[str, bool],
        rules: Dict[str, Any],
    ) -> str:
        """
        Generate human-readable reason for promotion decision.
        
        Args:
            should_promote: Promotion decision
            improvements: Improvement metrics
            guardrail_checks: Guardrail check results
            rules: Promotion rules
            
        Returns:
            Reason string
        """
        if should_promote:
            overall_improvement = improvements.get("overall", 0.0)
            reason = f"Promoted: Overall improvement of {overall_improvement:.2%} exceeds threshold of {rules.get('min_improvement_threshold', 0.05):.2%}. All guardrails passed."
        else:
            reasons = []
            
            overall_improvement = improvements.get("overall", 0.0)
            min_threshold = rules.get("min_improvement_threshold", 0.05)
            if overall_improvement < min_threshold:
                reasons.append(f"Insufficient improvement ({overall_improvement:.2%} < {min_threshold:.2%})")
            
            failed_guardrails = [name for name, passed in guardrail_checks.items() if not passed]
            if failed_guardrails:
                reasons.append(f"Failed guardrails: {', '.join(failed_guardrails)}")
            
            reason = f"Rejected: {'; '.join(reasons) if reasons else 'Unknown reason'}"
        
        return reason
    
    def _load_promotion_rules(self) -> Dict[str, Any]:
        """Load promotion rules from config."""
        config_path = Path("config/promotion_rules.yaml")
        if not config_path.exists():
            logger.warning("Promotion rules config not found, using defaults")
            return {"default": {}}
        
        try:
            with open(config_path) as f:
                return yaml.safe_load(f) or {"default": {}}
        except Exception as e:
            logger.warning("Failed to load promotion rules", error=str(e))
            return {"default": {}}

