"""Prompt generator - creates candidate prompt revisions."""
from typing import Dict, Any, Optional
from src.models.prompt import PromptVersion
from src.providers.factory import create_provider, ProviderType
import structlog

logger = structlog.get_logger()


class PromptGenerator:
    """Generates candidate prompt revisions based on failure analysis."""
    
    def __init__(self, provider_type: ProviderType = ProviderType.OPENAI):
        """
        Initialize prompt generator.
        
        Args:
            provider_type: LLM provider to use for generation
        """
        self.provider = create_provider(provider_type)
    
    async def generate_candidate(
        self,
        baseline_version: PromptVersion,
        failure_analysis: Dict[str, Any],
        rationale: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Generate a candidate prompt revision.
        
        Args:
            baseline_version: Current prompt version
            failure_analysis: Results from failure analysis
            rationale: Optional rationale for the generation
            
        Returns:
            Dictionary with:
                - template: New prompt template
                - rationale: Explanation of changes
                - changes: Description of what changed
        """
        generation_prompt = self._create_generation_prompt(
            baseline_version,
            failure_analysis,
            rationale,
        )
        
        try:
            from config.settings import settings
            response = await self.provider.generate(
                prompt=generation_prompt,
                system_prompt="You are an expert at improving LLM prompts based on failure analysis. Generate improved prompt versions that address identified issues while maintaining the original intent.",
                temperature=0.8,  # Higher temperature for creativity (can be made configurable if needed)
                max_tokens=settings.PROMPT_GENERATOR_MAX_TOKENS,
            )
            
            # Parse generated prompt
            generated = self._parse_generated_prompt(response.content, baseline_version.template)
            
            return {
                "template": generated["template"],
                "rationale": generated.get("rationale", response.content),
                "changes": generated.get("changes", "Generated based on failure analysis"),
                "raw_response": response.content,
            }
        except Exception as e:
            logger.error("Prompt generation failed", error=str(e))
            raise
    
    def _create_generation_prompt(
        self,
        baseline_version: PromptVersion,
        failure_analysis: Dict[str, Any],
        rationale: Optional[str],
    ) -> str:
        """
        Create prompt for generating candidate.
        
        Args:
            baseline_version: Current prompt version
            failure_analysis: Failure analysis results
            rationale: Optional rationale
            
        Returns:
            Generation prompt
        """
        analysis_summary = f"""
Failure Patterns: {', '.join(failure_analysis.get('patterns', []))}
Common Errors: {', '.join(failure_analysis.get('common_errors', []))}
Recommendations: {', '.join(failure_analysis.get('recommendations', []))}
"""
        
        prompt = f"""Generate an improved version of the following prompt based on failure analysis.

Current Prompt:
{baseline_version.template}

Failure Analysis:
{analysis_summary}

{f"Additional Context: {rationale}" if rationale else ""}

Generate an improved prompt that:
1. Addresses the identified failure patterns
2. Incorporates the recommendations
3. Maintains the original intent and structure
4. Is clear, specific, and effective

Provide:
1. The improved prompt template
2. A brief rationale explaining the changes
3. A summary of what changed

Format your response as:
PROMPT:
[improved prompt here]

RATIONALE:
[explanation of changes]

CHANGES:
[summary of changes]
"""
        return prompt
    
    def _parse_generated_prompt(self, response: str, baseline: str) -> Dict[str, Any]:
        """
        Parse generated prompt from LLM response.
        
        Args:
            response: LLM response
            baseline: Baseline prompt template
            
        Returns:
            Dictionary with template, rationale, and changes
        """
        import re
        
        # Try to extract sections
        prompt_match = re.search(r'PROMPT:?\s*(.*?)(?=\n(?:RATIONALE|CHANGES)|$)', response, re.IGNORECASE | re.DOTALL)
        rationale_match = re.search(r'RATIONALE:?\s*(.*?)(?=\n(?:CHANGES|$))', response, re.IGNORECASE | re.DOTALL)
        changes_match = re.search(r'CHANGES:?\s*(.*?)$', response, re.IGNORECASE | re.DOTALL)
        
        template = prompt_match.group(1).strip() if prompt_match else response.split("\n\n")[0].strip()
        rationale = rationale_match.group(1).strip() if rationale_match else "Generated based on failure analysis"
        changes = changes_match.group(1).strip() if changes_match else "See rationale"
        
        from config.settings import settings
        # If template extraction failed, use the whole response as template
        if not template or len(template) < settings.MIN_TEMPLATE_LENGTH:
            template = response.strip()
        
        return {
            "template": template,
            "rationale": rationale,
            "changes": changes,
        }

