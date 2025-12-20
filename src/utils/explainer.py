"""Utilities for generating natural language explanations."""
from typing import Optional
from src.models.prompt import PromptVersion
from sqlalchemy.orm import Session
from src.providers.factory import create_provider, ProviderType


async def generate_explanation(
    version: PromptVersion,
    db: Session,
) -> str:
    """
    Generate natural language explanation for a version.
    
    Args:
        version: Prompt version
        db: Database session
        
    Returns:
        Explanation string
    """
    provider = create_provider(ProviderType.OPENAI)
    
    # Get parent version for comparison
    parent_template = ""
    if version.parent_version_id:
        parent = db.query(PromptVersion).filter(
            PromptVersion.id == version.parent_version_id
        ).first()
        if parent:
            parent_template = parent.template
    
    prev_version_text = ""
    if parent_template:
        prev_version_text = f"Previous Version:\n{parent_template}\n\n"
    
    # Check if this version was rejected (from improvement cycles)
    from src.models.improvement import ImprovementCycle
    improvement_cycle = db.query(ImprovementCycle).filter(
        ImprovementCycle.candidate_version_id == version.id
    ).first()
    
    is_rejected = False
    rejection_reason = None
    if improvement_cycle and improvement_cycle.promotion_decision == "rejected":
        is_rejected = True
        rejection_reason = improvement_cycle.promotion_reason
    
    if is_rejected:
        prompt = f"""Explain why this prompt version was rejected.

Version: {version.version}
Status: {version.status}
Rejection Reason: {rejection_reason or "N/A"}

{prev_version_text}Rejected Version:
{version.template}

Provide a clear, concise explanation of:
1. What changed from the previous version (if applicable)
2. Why this version was rejected
3. What issues prevented its promotion

Keep the explanation under 200 words and make it accessible to non-technical users.
"""
    else:
        prompt = f"""Explain why this prompt version was created or promoted.

Version: {version.version}
Status: {version.status}
Promotion Reason: {version.promotion_reason or "N/A"}

{prev_version_text}Current Version:
{version.template}

Provide a clear, concise explanation of:
1. What changed from the previous version (if applicable)
2. Why this version was created/promoted
3. What improvements it brings

Keep the explanation under 200 words and make it accessible to non-technical users.
"""
    
    try:
        from config.settings import settings
        response = await provider.generate(
            prompt=prompt,
            system_prompt="You are an expert at explaining technical changes in simple, clear language.",
            temperature=settings.EXPLAINER_TEMPERATURE,
            max_tokens=settings.EXPLAINER_MAX_TOKENS,
        )
        return response.content
    except Exception:
        # Fallback explanation
        return version.promotion_reason or f"Version {version.version} was created to improve prompt performance."

