"""Anthropic provider implementation."""
from anthropic import AsyncAnthropic
from typing import Optional, Dict, Any
import structlog
from .base import LLMProvider, LLMResponse, ProviderType

logger = structlog.get_logger()

# Anthropic pricing per 1M tokens (as of 2024)
# Format: {model: {"input": price_per_1M, "output": price_per_1M}}
ANTHROPIC_PRICING = {
    "claude-3-opus-20240229": {"input": 15.0, "output": 75.0},
    "claude-3-sonnet-20240229": {"input": 3.0, "output": 15.0},
    "claude-3-haiku-20240307": {"input": 0.25, "output": 1.25},
    "claude-2.1": {"input": 8.0, "output": 24.0},
    "claude-2.0": {"input": 8.0, "output": 24.0},
}


class AnthropicProvider(LLMProvider):
    """Anthropic API provider."""
    
    def __init__(self, api_key: Optional[str] = None, default_model: Optional[str] = None, **kwargs):
        """
        Initialize Anthropic provider.
        
        Args:
            api_key: Anthropic API key
            default_model: Default model to use
            **kwargs: Additional configuration
        """
        super().__init__(api_key, **kwargs)
        from config.settings import settings
        self.default_model = default_model or settings.DEFAULT_ANTHROPIC_MODEL
        self.client = AsyncAnthropic(api_key=api_key) if api_key else None
    
    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> LLMResponse:
        """
        Generate a response using Anthropic API.
        
        Args:
            prompt: User prompt
            system_prompt: Optional system prompt
            model: Model name (defaults to self.default_model)
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate (required for Anthropic)
            **kwargs: Additional Anthropic API parameters
            
        Returns:
            LLMResponse with generated content
        """
        if not self.client:
            raise ValueError("Anthropic API key not provided")
        
        model = model or self.default_model
        max_tokens = max_tokens or 1024  # Anthropic requires max_tokens
        
        try:
            response = await self.client.messages.create(
                model=model,
                max_tokens=max_tokens,
                temperature=temperature,
                system=system_prompt,
                messages=[{"role": "user", "content": prompt}],
                **kwargs
            )
            
            content = response.content[0].text if response.content else ""
            
            # Anthropic provides usage information
            usage = {
                "input_tokens": response.usage.input_tokens,
                "output_tokens": response.usage.output_tokens,
            }
            
            # Calculate cost
            cost = self._calculate_cost(
                usage["input_tokens"],
                usage["output_tokens"],
                model
            )
            
            return LLMResponse(
                content=content,
                model=model,
                provider=ProviderType.ANTHROPIC,
                usage=usage,
                cost=cost,
                finish_reason=response.stop_reason,
            )
        except Exception as e:
            logger.error("Anthropic API error", error=str(e), model=model)
            raise
    
    def estimate_cost(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        model: Optional[str] = None,
        max_tokens: Optional[int] = None,
    ) -> float:
        """
        Estimate the cost of a generation.
        
        Args:
            prompt: User prompt
            system_prompt: Optional system prompt
            model: Model name
            max_tokens: Maximum tokens to generate
            
        Returns:
            Estimated cost in USD
        """
        model = model or self.default_model
        max_tokens = max_tokens or 1024
        
        # Estimate input tokens
        input_text = (system_prompt or "") + prompt
        input_tokens = self._count_tokens(input_text)
        
        # Estimate output tokens
        output_tokens = max_tokens
        
        return self._calculate_cost(input_tokens, output_tokens, model)
    
    def _calculate_cost(self, input_tokens: int, output_tokens: int, model: str) -> float:
        """
        Calculate cost based on token usage.
        
        Args:
            input_tokens: Number of input tokens
            output_tokens: Number of output tokens
            model: Model name
            
        Returns:
            Cost in USD
        """
        if model not in ANTHROPIC_PRICING:
            logger.warning("Unknown model pricing", model=model)
            return 0.0
        
        pricing = ANTHROPIC_PRICING[model]
        input_cost = (input_tokens / 1_000_000) * pricing["input"]
        output_cost = (output_tokens / 1_000_000) * pricing["output"]
        
        return input_cost + output_cost
    
    def get_default_model(self) -> str:
        """Get the default model."""
        return self.default_model
    
    def _count_tokens(self, text: str) -> int:
        """
        Rough token count estimation for Anthropic.
        Anthropic uses a different tokenizer, but for estimation we use 1 token ≈ 4 characters.
        
        Args:
            text: Text to count tokens for
            
        Returns:
            Estimated token count
        """
        return len(text) // 4

