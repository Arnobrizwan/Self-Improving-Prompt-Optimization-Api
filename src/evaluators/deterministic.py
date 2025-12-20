"""Deterministic evaluators (JSON schema, regex, constraints)."""
import json
import re
from typing import Dict, Any, Optional
import jsonschema
from jsonschema import validate, ValidationError
from .base import Evaluator, EvaluationResult


class JSONSchemaEvaluator(Evaluator):
    """Evaluator that validates output against JSON Schema."""
    
    async def evaluate(
        self,
        input_data: Dict[str, Any],
        expected_output: Optional[Dict[str, Any]],
        actual_output: str,
        schema: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> EvaluationResult:
        """
        Validate output against JSON Schema.
        
        Args:
            input_data: Input data
            expected_output: Expected output (not used for schema validation)
            actual_output: Actual output to validate
            schema: JSON Schema to validate against
            **kwargs: Additional parameters
            
        Returns:
            EvaluationResult
        """
        if not schema:
            # If no schema, give a neutral score instead of 0.0
            return EvaluationResult(
                score=0.5,
                passed=False,
                reason="No schema provided - cannot validate format",
            )
        
        try:
            # Try to parse as JSON
            try:
                parsed_output = json.loads(actual_output)
            except json.JSONDecodeError as e:
                return EvaluationResult(
                    score=0.0,
                    passed=False,
                    reason=f"Invalid JSON: {str(e)}",
                )
            
            # Validate against schema
            validate(instance=parsed_output, schema=schema)
            
            return EvaluationResult(
                score=1.0,
                passed=True,
                reason="Output matches schema",
            )
        except ValidationError as e:
            return EvaluationResult(
                score=0.0,
                passed=False,
                reason=f"Schema validation failed: {e.message}",
                metadata={"validation_error": str(e)},
            )


class RegexEvaluator(Evaluator):
    """Evaluator that checks output against regex patterns."""
    
    async def evaluate(
        self,
        input_data: Dict[str, Any],
        expected_output: Optional[Dict[str, Any]],
        actual_output: str,
        pattern: Optional[str] = None,
        must_match: bool = True,
        **kwargs
    ) -> EvaluationResult:
        """
        Validate output against regex pattern.
        
        Args:
            input_data: Input data
            expected_output: Expected output (not used)
            actual_output: Actual output to validate
            pattern: Regex pattern to match
            must_match: If True, pattern must match; if False, pattern must not match
            **kwargs: Additional parameters
            
        Returns:
            EvaluationResult
        """
        if not pattern:
            return EvaluationResult(
                score=0.0,
                passed=False,
                reason="No pattern provided",
            )
        
        try:
            match = re.search(pattern, actual_output, re.MULTILINE | re.DOTALL)
            matches = match is not None
            
            if (must_match and matches) or (not must_match and not matches):
                return EvaluationResult(
                    score=1.0,
                    passed=True,
                    reason=f"Pattern {'matched' if must_match else 'did not match'} as expected",
                )
            else:
                return EvaluationResult(
                    score=0.0,
                    passed=False,
                    reason=f"Pattern {'did not match' if must_match else 'matched unexpectedly'}",
                )
        except re.error as e:
            return EvaluationResult(
                score=0.0,
                passed=False,
                reason=f"Invalid regex pattern: {str(e)}",
            )


class ConstraintEvaluator(Evaluator):
    """Evaluator that checks output against constraints."""
    
    async def evaluate(
        self,
        input_data: Dict[str, Any],
        expected_output: Optional[Dict[str, Any]],
        actual_output: str,
        constraints: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> EvaluationResult:
        """
        Validate output against constraints.
        
        Args:
            input_data: Input data
            expected_output: Expected output (not used)
            actual_output: Actual output to validate
            constraints: Dictionary of constraints:
                - min_length: Minimum length
                - max_length: Maximum length
                - contains: List of strings that must be present
                - not_contains: List of strings that must not be present
                - equals: Exact string match
            **kwargs: Additional parameters
            
        Returns:
            EvaluationResult
        """
        if not constraints:
            return EvaluationResult(
                score=0.0,
                passed=False,
                reason="No constraints provided",
            )
        
        errors = []
        score = 1.0
        
        # Check length constraints
        if "min_length" in constraints:
            if len(actual_output) < constraints["min_length"]:
                errors.append(f"Output too short: {len(actual_output)} < {constraints['min_length']}")
                score = 0.0
        
        if "max_length" in constraints:
            if len(actual_output) > constraints["max_length"]:
                errors.append(f"Output too long: {len(actual_output)} > {constraints['max_length']}")
                score = 0.0
        
        # Check contains constraints
        if "contains" in constraints:
            for required in constraints["contains"]:
                if required not in actual_output:
                    errors.append(f"Output missing required text: '{required}'")
                    score = 0.0
        
        # Check not_contains constraints
        if "not_contains" in constraints:
            for forbidden in constraints["not_contains"]:
                if forbidden in actual_output:
                    errors.append(f"Output contains forbidden text: '{forbidden}'")
                    score = 0.0
        
        # Check equals constraint
        if "equals" in constraints:
            if actual_output.strip() != constraints["equals"].strip():
                errors.append("Output does not match expected exact string")
                score = 0.0
        
        return EvaluationResult(
            score=score,
            passed=len(errors) == 0,
            reason="All constraints satisfied" if len(errors) == 0 else "; ".join(errors),
            metadata={"constraint_errors": errors} if errors else None,
        )

