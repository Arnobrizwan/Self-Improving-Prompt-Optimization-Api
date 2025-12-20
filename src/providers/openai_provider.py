"""OpenAI provider implementation."""
import openai
from typing import Optional, Dict, Any
from openai import AsyncOpenAI
import structlog
from .base import LLMProvider, LLMResponse, ProviderType

logger = structlog.get_logger()

# OpenAI pricing per 1K tokens (as of 2024)
# Format: {model: {"input": price_per_1k, "output": price_per_1k}}
OPENAI_PRICING = {
    "gpt-4": {"input": 0.03, "output": 0.06},
    "gpt-4-turbo-preview": {"input": 0.01, "output": 0.03},
    "gpt-4-1106-preview": {"input": 0.01, "output": 0.03},
    "gpt-3.5-turbo": {"input": 0.0015, "output": 0.002},
    "gpt-3.5-turbo-16k": {"input": 0.003, "output": 0.004},
}


class OpenAIProvider(LLMProvider):
    """OpenAI API provider."""
    
    def __init__(self, api_key: Optional[str] = None, default_model: Optional[str] = None, **kwargs):
        """
        Initialize OpenAI provider.
        
        Args:
            api_key: OpenAI API key
            default_model: Default model to use
            **kwargs: Additional configuration
        """
        super().__init__(api_key, **kwargs)
        from config.settings import settings
        self.default_model = default_model or settings.DEFAULT_OPENAI_MODEL
        self.client = AsyncOpenAI(api_key=api_key) if api_key else None
    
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
        Generate a response using OpenAI API.
        
        Args:
            prompt: User prompt
            system_prompt: Optional system prompt
            model: Model name (defaults to self.default_model)
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            **kwargs: Additional OpenAI API parameters
            
        Returns:
            LLMResponse with generated content
        """
        if not self.client:
            raise ValueError("OpenAI API key not provided")
        
        model = model or self.default_model
        
        # Validate model name
        if model not in OPENAI_PRICING and not model.startswith("gpt-4") and not model.startswith("gpt-3.5"):
            logger.warning(f"Unknown or invalid model: {model}. Using gpt-3.5-turbo as fallback.")
            model = "gpt-3.5-turbo"
        
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        try:
            response = await self.client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                **kwargs
            )
            
            content = response.choices[0].message.content
            usage = {
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
                "total_tokens": response.usage.total_tokens,
            }
            
            # Calculate cost
            cost = self._calculate_cost(
                usage["prompt_tokens"],
                usage["completion_tokens"],
                model
            )
            
            return LLMResponse(
                content=content or "",
                model=model,
                provider=ProviderType.OPENAI,
                usage=usage,
                cost=cost,
                finish_reason=response.choices[0].finish_reason,
            )
        except Exception as e:
            logger.error("OpenAI API error", error=str(e), model=model)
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
        
        # Estimate input tokens
        input_text = (system_prompt or "") + prompt
        input_tokens = self._count_tokens(input_text)
        
        # Estimate output tokens (use max_tokens if provided, else estimate)
        output_tokens = max_tokens or (input_tokens // 2)
        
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
        if model not in OPENAI_PRICING:
            logger.warning("Unknown model pricing", model=model)
            return 0.0
        
        pricing = OPENAI_PRICING[model]
        input_cost = (input_tokens / 1000) * pricing["input"]
        output_cost = (output_tokens / 1000) * pricing["output"]
        
        return input_cost + output_cost
    
    def get_default_model(self) -> str:
        """Get the default model."""
        return self.default_model
    
    def _count_tokens(self, text: str) -> int:
        """
        Rough token count estimation for OpenAI.
        OpenAI uses tiktoken, but for estimation we use 1 token ≈ 4 characters.
        
        Args:
            text: Text to count tokens for
            
        Returns:
            Estimated token count
        """
        return len(text) // 4

