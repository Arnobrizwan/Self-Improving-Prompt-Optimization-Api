"""Base evaluator interface."""
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from pydantic import BaseModel


class EvaluationResult(BaseModel):
    """Result of an evaluation."""
    score: float  # 0.0 to 1.0
    passed: bool
    reason: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class Evaluator(ABC):
    """Base class for evaluators."""
    
    @abstractmethod
    async def evaluate(
        self,
        input_data: Dict[str, Any],
        expected_output: Optional[Dict[str, Any]],
        actual_output: str,
        **kwargs
    ) -> EvaluationResult:
        """
        Evaluate an output.
        
        Args:
            input_data: Input data for the test case
            expected_output: Expected output (if available)
            actual_output: Actual output from the LLM
            **kwargs: Additional evaluation parameters
            
        Returns:
            EvaluationResult with score and metadata
        """
        pass

