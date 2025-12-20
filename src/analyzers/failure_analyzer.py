"""Failure analyzer - identifies patterns in failed cases."""
from typing import List, Dict, Any, Optional
from src.models.evaluation import EvaluationResult, EvaluationRun
from src.providers.factory import create_provider, ProviderType
from config.settings import settings
import structlog

logger = structlog.get_logger()


class FailureAnalyzer:
    """Analyzes evaluation failures to identify patterns."""
    
    def __init__(self, provider_type: ProviderType = ProviderType.OPENAI):
        """
        Initialize failure analyzer.
        
        Args:
            provider_type: LLM provider to use for analysis
        """
        self.provider = create_provider(provider_type)
    
    async def analyze_failures(
        self,
        evaluation_run: EvaluationRun,
        failed_results: List[EvaluationResult],
        max_cases: int = 10,
    ) -> Dict[str, Any]:
        """
        Analyze failed cases to identify patterns.
        
        Args:
            evaluation_run: Evaluation run
            failed_results: List of failed evaluation results
            max_cases: Maximum number of cases to analyze in detail
            
        Returns:
            Dictionary with analysis results:
                - patterns: Identified failure patterns
                - common_errors: Common error types
                - recommendations: Recommendations for improvement
                - rationale: Explanation of findings
        """
        if not failed_results:
            return {
                "patterns": [],
                "common_errors": [],
                "recommendations": [],
                "rationale": "No failures to analyze",
            }
        
        # Prepare failure cases for analysis
        cases_to_analyze = failed_results[:max_cases]
        failure_summary = self._summarize_failures(cases_to_analyze)
        
        # Use LLM to analyze patterns
        analysis_prompt = self._create_analysis_prompt(failure_summary, evaluation_run)
        
        try:
            response = await self.provider.generate(
                prompt=analysis_prompt,
                system_prompt="You are an expert at analyzing LLM prompt failures and identifying improvement opportunities.",
                temperature=settings.FAILURE_ANALYZER_TEMPERATURE,
                max_tokens=settings.FAILURE_ANALYZER_MAX_TOKENS,
            )
            
            # Parse analysis (structured response expected)
            analysis = self._parse_analysis(response.content)
            
            return {
                "patterns": analysis.get("patterns", []),
                "common_errors": analysis.get("common_errors", []),
                "recommendations": analysis.get("recommendations", []),
                "rationale": analysis.get("rationale", response.content),
                "raw_analysis": response.content,
            }
        except Exception as e:
            logger.error("Failure analysis failed", error=str(e))
            return {
                "patterns": [],
                "common_errors": ["Analysis error: " + str(e)],
                "recommendations": [],
                "rationale": f"Failed to analyze: {str(e)}",
            }
    
    def _summarize_failures(self, failed_results: List[EvaluationResult]) -> str:
        """
        Create a summary of failed cases.
        
        Args:
            failed_results: List of failed results
            
        Returns:
            Summary string
        """
        summary_parts = []
        
        for idx, result in enumerate(failed_results, 1):
            summary_parts.append(f"\n--- Failure Case {idx} ---")
            summary_parts.append(f"Input: {result.input_data}")
            if result.expected_output:
                summary_parts.append(f"Expected: {result.expected_output}")
            from config.settings import settings
            summary_parts.append(f"Actual: {result.actual_output[:settings.OUTPUT_TRUNCATE_LENGTH]}")
            if result.error_message:
                summary_parts.append(f"Error: {result.error_message}")
            if result.scores:
                summary_parts.append(f"Scores: {result.scores}")
            # Note: EvaluationResult doesn't have a 'reason' field, use error_message or scores
        
        return "\n".join(summary_parts)
    
    def _create_analysis_prompt(self, failure_summary: str, evaluation_run: EvaluationRun) -> str:
        """
        Create prompt for failure analysis.
        
        Args:
            failure_summary: Summary of failures
            evaluation_run: Evaluation run context
            
        Returns:
            Analysis prompt
        """
        return f"""Analyze the following failed evaluation cases and identify:

1. **Common Patterns**: What patterns do you see across failures?
2. **Root Causes**: What are the likely root causes?
3. **Improvement Opportunities**: Specific recommendations for improving the prompt

Failed Cases:
{failure_summary}

Provide your analysis in a structured format with:
- patterns: List of identified patterns
- common_errors: List of common error types
- recommendations: List of specific improvement recommendations
- rationale: Explanation of your findings
"""
    
    def _parse_analysis(self, text: str) -> Dict[str, Any]:
        """
        Parse analysis response from LLM.
        
        Args:
            text: Analysis text
            
        Returns:
            Parsed analysis dictionary
        """
        # Simple parsing - look for structured sections
        # In production, you might want to use structured output or JSON mode
        import re
        
        patterns = []
        common_errors = []
        recommendations = []
        rationale = text
        
        # Try to extract patterns
        pattern_section = re.search(r'patterns?[:\-]?\s*(.*?)(?=\n(?:common|recommendations|rationale)|$)', text, re.IGNORECASE | re.DOTALL)
        if pattern_section:
            patterns_text = pattern_section.group(1)
            patterns = [p.strip() for p in re.split(r'[•\-\*]', patterns_text) if p.strip()]
        
        # Try to extract common errors
        error_section = re.search(r'common\s+errors?[:\-]?\s*(.*?)(?=\n(?:recommendations|rationale)|$)', text, re.IGNORECASE | re.DOTALL)
        if error_section:
            errors_text = error_section.group(1)
            common_errors = [e.strip() for e in re.split(r'[•\-\*]', errors_text) if e.strip()]
        
        # Try to extract recommendations
        rec_section = re.search(r'recommendations?[:\-]?\s*(.*?)(?=\n(?:rationale|$))', text, re.IGNORECASE | re.DOTALL)
        if rec_section:
            rec_text = rec_section.group(1)
            recommendations = [r.strip() for r in re.split(r'[•\-\*]', rec_text) if r.strip()]
        
        return {
            "patterns": patterns[:settings.DEFAULT_TOP_RESULTS],
            "common_errors": common_errors[:settings.DEFAULT_TOP_RESULTS],
            "recommendations": recommendations[:settings.DEFAULT_TOP_RESULTS],
            "rationale": rationale,
        }

