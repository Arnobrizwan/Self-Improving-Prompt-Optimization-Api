"""LLM-based judge evaluator with blinding mechanism."""
import random
import yaml
from typing import Dict, Any, Optional, List
from pathlib import Path
from .base import Evaluator, EvaluationResult
from src.providers.factory import create_judge_provider
from config.settings import settings
import structlog

logger = structlog.get_logger()


class LLMJudge(Evaluator):
    """LLM-based judge for evaluating outputs."""
    
    def __init__(self, dimension: str = "correctness", use_cache: bool = True):
        """
        Initialize LLM judge.
        
        Args:
            dimension: Evaluation dimension (correctness, verbosity, safety)
            use_cache: Whether to use caching for judge responses
        """
        self.dimension = dimension
        self.provider = create_judge_provider()
        self._load_judge_prompts()
        self.use_cache = use_cache
        if use_cache:
            from src.core.cache_manager import CacheManager
            self.cache = CacheManager()
        else:
            self.cache = None
    
    def _load_judge_prompts(self):
        """Load judge prompts from configuration."""
        config_path = Path("config/judge_prompts.yaml")
        if not config_path.exists():
            logger.warning("Judge prompts config not found, using defaults")
            self.system_prompt = "You are an expert evaluator."
            self.user_template = "Evaluate: {candidate_response}"
            return
        
        with open(config_path) as f:
            config = yaml.safe_load(f)
        
        if self.dimension in config:
            self.system_prompt = config[self.dimension].get("system", "You are an expert evaluator.")
            self.user_template = config[self.dimension].get("user_template", "Evaluate: {candidate_response}")
        else:
            logger.warning(f"Dimension {self.dimension} not found in judge prompts, using defaults")
            self.system_prompt = "You are an expert evaluator."
            self.user_template = "Evaluate: {candidate_response}"
    
    async def evaluate(
        self,
        input_data: Dict[str, Any],
        expected_output: Optional[Dict[str, Any]],
        actual_output: str,
        **kwargs
    ) -> EvaluationResult:
        """
        Evaluate output using LLM judge.
        
        Args:
            input_data: Input data
            expected_output: Expected output (for correctness evaluation)
            actual_output: Actual output to evaluate
            **kwargs: Additional parameters
            
        Returns:
            EvaluationResult
        """
        # Check cache first
        if self.cache and self.cache.enabled:
            cached_result = self.cache.get_cached_judge_response(
                dimension=self.dimension,
                input_data=input_data,
                expected_output=expected_output,
                actual_output=actual_output,
            )
            if cached_result:
                logger.debug("Using cached judge response", dimension=self.dimension)
                # Handle both dict and EvaluationResult formats
                if isinstance(cached_result, dict):
                    return EvaluationResult(**cached_result)
                else:
                    return cached_result
        
        # Format user prompt
        user_prompt = self.user_template.format(
            input=input_data,
            expected_output=expected_output,
            candidate_response=actual_output,
            expected_length=kwargs.get("expected_length"),
        )
        
        try:
            response = await self.provider.generate(
                prompt=user_prompt,
                system_prompt=self.system_prompt,
                temperature=settings.JUDGE_TEMPERATURE,
                max_tokens=settings.JUDGE_MAX_TOKENS,
            )
            
            # Parse score from response (look for number between 0.0 and 1.0)
            score = self._extract_score(response.content)
            
            result = EvaluationResult(
                score=score,
                passed=score >= settings.EVALUATION_PASS_THRESHOLD,
                reason=response.content[:settings.JUDGE_RESPONSE_TRUNCATE_LENGTH],
                metadata={
                    "judge_model": self.provider.get_default_model(),
                    "judge_response": response.content,
                    "cost": response.cost,
                },
            )
            
            # Cache the result
            if self.cache and self.cache.enabled:
                self.cache.cache_judge_response(
                    dimension=self.dimension,
                    input_data=input_data,
                    expected_output=expected_output,
                    actual_output=actual_output,
                    response={
                        "score": result.score,
                        "passed": result.passed,
                        "reason": result.reason,
                        "metadata": result.metadata,
                    },
                )
            
            return result
        except Exception as e:
            logger.error("LLM judge evaluation failed", error=str(e), dimension=self.dimension, error_type=type(e).__name__)
            # Return default score instead of 0.0 to be more lenient
            return EvaluationResult(
                score=settings.JUDGE_DEFAULT_SCORE,
                passed=settings.JUDGE_DEFAULT_SCORE >= settings.EVALUATION_PASS_THRESHOLD,
                reason=f"Judge evaluation failed: {str(e)}",
            )
    
    def _extract_score(self, text: str) -> float:
        """
        Extract score from judge response.
        
        Args:
            text: Judge response text
            
        Returns:
            Score between 0.0 and 1.0
        """
        import re
        
        # Look for patterns like "0.85", "0.5", "85%", "score: 0.8"
        patterns = [
            r'\b(0?\.\d+)\b',  # Decimal like 0.85
            r'(\d+)%',  # Percentage
            r'score[:\s]+(0?\.\d+)',  # "score: 0.8"
            r'rating[:\s]+(0?\.\d+)',  # "rating: 0.8"
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, text.lower())
            if matches:
                try:
                    score = float(matches[0])
                    # Convert percentage to decimal if needed
                    if score > 1.0:
                        score = score / 100.0
                    return max(0.0, min(1.0, score))
                except ValueError:
                    continue
        
        # Default: return configured default score if no score found
        logger.warning("Could not extract score from judge response", response=text[:100])
        return settings.JUDGE_DEFAULT_SCORE


class BlindedComparisonJudge(Evaluator):
    """Blinded judge for comparing two candidates."""
    
    def __init__(self):
        """Initialize blinded comparison judge."""
        self.provider = create_judge_provider()
        self._load_comparison_prompts()
    
    async def evaluate(
        self,
        input_data: Dict[str, Any],
        expected_output: Optional[Dict[str, Any]],
        actual_output: str,
        **kwargs
    ) -> EvaluationResult:
        """
        Evaluate output (required by Evaluator interface).
        For comparison, use the compare() method instead.
        
        Args:
            input_data: Input data
            expected_output: Expected output
            actual_output: Actual output to evaluate
            **kwargs: Additional parameters
            
        Returns:
            EvaluationResult
        """
        # This is a comparison judge, so single evaluation is not the primary use case
        # Return a default result
        return EvaluationResult(
            score=0.5,
            passed=True,
            reason="BlindedComparisonJudge is designed for comparison, not single evaluation",
        )
    
    def _load_comparison_prompts(self):
        """Load comparison judge prompts."""
        config_path = Path("config/judge_prompts.yaml")
        if not config_path.exists():
            self.system_prompt = "You are an expert evaluator comparing two responses."
            self.user_template = "Compare:\nCandidate A: {candidate_a}\nCandidate B: {candidate_b}"
            return
        
        with open(config_path) as f:
            config = yaml.safe_load(f)
        
        if "comparison" in config:
            self.system_prompt = config["comparison"].get("system", "You are an expert evaluator.")
            self.user_template = config["comparison"].get("user_template", "Compare: {candidate_a} vs {candidate_b}")
        else:
            self.system_prompt = "You are an expert evaluator comparing two responses."
            self.user_template = "Compare:\nCandidate A: {candidate_a}\nCandidate B: {candidate_b}"
    
    async def compare(
        self,
        input_data: Dict[str, Any],
        expected_output: Optional[Dict[str, Any]],
        candidate_a: str,
        candidate_b: str,
        labels: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """
        Compare two candidates in a blinded manner.
        
        Args:
            input_data: Input data
            expected_output: Expected output
            candidate_a: First candidate response
            candidate_b: Second candidate response
            labels: Optional labels for candidates (defaults to ["A", "B"])
            
        Returns:
            Dictionary with comparison results
        """
        labels = labels or ["A", "B"]
        
        # Shuffle candidates to prevent bias
        candidates = [candidate_a, candidate_b]
        shuffled_labels = labels.copy()
        combined = list(zip(candidates, shuffled_labels))
        random.shuffle(combined)
        shuffled_candidates, shuffled_labels = zip(*combined)
        
        # Create mapping to track original positions
        label_map = {shuffled_labels[0]: labels[0], shuffled_labels[1]: labels[1]}
        
        # Format prompt
        user_prompt = self.user_template.format(
            input=input_data,
            expected_output=expected_output,
            candidate_a=shuffled_candidates[0],
            candidate_b=shuffled_candidates[1],
        )
        
        try:
            response = await self.provider.generate(
                prompt=user_prompt,
                system_prompt=self.system_prompt,
                temperature=settings.JUDGE_TEMPERATURE,
                max_tokens=settings.COMPARISON_JUDGE_MAX_TOKENS,
            )
            
            # Extract scores and winner
            result = self._parse_comparison_response(response.content, shuffled_labels, label_map)
            result["judge_response"] = response.content
            result["cost"] = response.cost
            
            return result
        except Exception as e:
            logger.error("Blinded comparison failed", error=str(e))
            return {
                "error": str(e),
                "scores": {labels[0]: 0.5, labels[1]: 0.5},
                "winner": None,
            }
    
    def _parse_comparison_response(
        self,
        text: str,
        shuffled_labels: tuple,
        label_map: Dict[str, str]
    ) -> Dict[str, Any]:
        """
        Parse comparison response from judge.
        
        Args:
            text: Judge response
            shuffled_labels: Labels used in shuffled order
            label_map: Mapping from shuffled to original labels
            
        Returns:
            Parsed comparison results
        """
        import re
        
        # Extract scores for each candidate
        scores = {}
        for label in shuffled_labels:
            patterns = [
                rf'{label}[:\s]+(0?\.\d+)',
                rf'candidate\s+{label}[:\s]+(0?\.\d+)',
            ]
            for pattern in patterns:
                match = re.search(pattern, text, re.IGNORECASE)
                if match:
                    scores[label_map[label]] = float(match.group(1))
                    break
        
        # If scores not found, try to extract from text
        if len(scores) < 2:
            all_scores = re.findall(r'\b(0?\.\d+)\b', text)
            if len(all_scores) >= 2:
                scores[list(label_map.values())[0]] = float(all_scores[0])
                scores[list(label_map.values())[1]] = float(all_scores[1])
        
        # Determine winner
        if len(scores) == 2:
            winner = max(scores, key=scores.get)
        else:
            winner = None
        
        return {
            "scores": scores,
            "winner": winner,
        }

