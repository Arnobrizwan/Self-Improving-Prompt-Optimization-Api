"""Factory for creating LLM providers."""
from typing import Optional
from config.settings import settings
from .base import LLMProvider, ProviderType
from .openai_provider import OpenAIProvider
from .anthropic_provider import AnthropicProvider
import structlog

logger = structlog.get_logger()


def create_provider(
    provider_type: ProviderType,
    api_key: Optional[str] = None,
    **kwargs
) -> LLMProvider:
    """
    Create an LLM provider instance.
    
    Args:
        provider_type: Type of provider to create
        api_key: API key (uses settings if not provided)
        **kwargs: Additional provider-specific configuration
        
    Returns:
        LLMProvider instance
    """
    if provider_type == ProviderType.OPENAI:
        api_key = api_key or settings.OPENAI_API_KEY
        return OpenAIProvider(api_key=api_key, **kwargs)
    elif provider_type == ProviderType.ANTHROPIC:
        api_key = api_key or settings.ANTHROPIC_API_KEY
        return AnthropicProvider(api_key=api_key, **kwargs)
    else:
        raise ValueError(f"Unknown provider type: {provider_type}")


def create_judge_provider(**kwargs) -> LLMProvider:
    """
    Create a provider for judge LLM (uses separate API key for blinding).
    
    Args:
        **kwargs: Additional provider-specific configuration
        
    Returns:
        LLMProvider instance for judging
    """
    judge_api_key = settings.JUDGE_OPENAI_API_KEY or settings.OPENAI_API_KEY
    judge_model = kwargs.pop("model", settings.JUDGE_MODEL)
    
    return OpenAIProvider(
        api_key=judge_api_key,
        default_model=judge_model,
        **kwargs
    )

