"""Cache manager for evaluation results and judge responses."""
import json
import hashlib
from typing import Optional, Any, Dict
from datetime import timedelta
import redis
from config.settings import settings
import structlog

logger = structlog.get_logger()


class CacheManager:
    """Manages caching for evaluation results and judge responses."""
    
    def __init__(self):
        """Initialize cache manager."""
        try:
            self.redis_client = redis.from_url(settings.REDIS_URL, decode_responses=True)
            self.redis_client.ping()
            self.enabled = True
            logger.info("Redis cache enabled")
        except Exception as e:
            logger.warning("Redis not available, caching disabled", error=str(e))
            self.redis_client = None
            self.enabled = False
    
    def _generate_key(self, prefix: str, *args, **kwargs) -> str:
        """
        Generate cache key from arguments.
        
        Args:
            prefix: Key prefix
            *args: Positional arguments
            **kwargs: Keyword arguments
            
        Returns:
            Cache key string
        """
        # Create a deterministic string from arguments
        key_parts = [prefix]
        key_parts.extend(str(arg) for arg in args)
        key_parts.extend(f"{k}:{v}" for k, v in sorted(kwargs.items()))
        
        key_string = "|".join(key_parts)
        # Hash if too long
        from config.settings import settings
        if len(key_string) > settings.CACHE_KEY_MAX_LENGTH:
            key_string = hashlib.sha256(key_string.encode()).hexdigest()
        
        return f"promptopt:{key_string}"
    
    def get(self, key: str) -> Optional[Any]:
        """
        Get value from cache.
        
        Args:
            key: Cache key
            
        Returns:
            Cached value or None
        """
        if not self.enabled:
            return None
        
        try:
            value = self.redis_client.get(key)
            if value:
                return json.loads(value)
        except Exception as e:
            logger.warning("Cache get failed", key=key, error=str(e))
        
        return None
    
    def set(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None,
    ) -> bool:
        """
        Set value in cache.
        
        Args:
            key: Cache key
            value: Value to cache
            ttl: Time to live in seconds (defaults to 7 days)
            
        Returns:
            True if successful
        """
        if not self.enabled:
            return False
        
        if ttl is None:
            ttl = 7 * 24 * 60 * 60  # 7 days default
        
        try:
            serialized = json.dumps(value)
            self.redis_client.setex(key, ttl, serialized)
            return True
        except Exception as e:
            logger.warning("Cache set failed", key=key, error=str(e))
            return False
    
    def delete(self, key: str) -> bool:
        """
        Delete value from cache.
        
        Args:
            key: Cache key
            
        Returns:
            True if successful
        """
        if not self.enabled:
            return False
        
        try:
            self.redis_client.delete(key)
            return True
        except Exception as e:
            logger.warning("Cache delete failed", key=key, error=str(e))
            return False
    
    def cache_judge_response(
        self,
        dimension: str,
        input_data: Dict[str, Any],
        expected_output: Optional[Dict[str, Any]],
        actual_output: str,
        response: Any,
        ttl: Optional[int] = None,
    ) -> bool:
        """
        Cache judge LLM response.
        
        Args:
            dimension: Evaluation dimension
            input_data: Input data
            expected_output: Expected output
            actual_output: Actual output
            response: Judge response to cache
            ttl: Time to live in seconds
            
        Returns:
            True if cached successfully
        """
        key = self._generate_key(
            "judge",
            dimension=dimension,
            input_hash=hashlib.sha256(json.dumps(input_data, sort_keys=True).encode()).hexdigest()[:16],
            expected_hash=hashlib.sha256(json.dumps(expected_output or {}, sort_keys=True).encode()).hexdigest()[:16],
            output_hash=hashlib.sha256(actual_output.encode()).hexdigest()[:16],
        )
        
        return self.set(key, response, ttl)
    
    def get_cached_judge_response(
        self,
        dimension: str,
        input_data: Dict[str, Any],
        expected_output: Optional[Dict[str, Any]],
        actual_output: str,
    ) -> Optional[Any]:
        """
        Get cached judge response.
        
        Args:
            dimension: Evaluation dimension
            input_data: Input data
            expected_output: Expected output
            actual_output: Actual output
            
        Returns:
            Cached response or None
        """
        key = self._generate_key(
            "judge",
            dimension=dimension,
            input_hash=hashlib.sha256(json.dumps(input_data, sort_keys=True).encode()).hexdigest()[:16],
            expected_hash=hashlib.sha256(json.dumps(expected_output or {}, sort_keys=True).encode()).hexdigest()[:16],
            output_hash=hashlib.sha256(actual_output.encode()).hexdigest()[:16],
        )
        
        return self.get(key)
    
    def cache_evaluation_result(
        self,
        prompt_version_id: int,
        test_case_id: int,
        input_data: Dict[str, Any],
        result: Any,
        ttl: Optional[int] = None,
    ) -> bool:
        """
        Cache evaluation result.
        
        Args:
            prompt_version_id: Prompt version ID
            test_case_id: Test case ID
            input_data: Input data
            result: Result to cache
            ttl: Time to live in seconds
            
        Returns:
            True if cached successfully
        """
        key = self._generate_key(
            "eval",
            prompt_version_id=prompt_version_id,
            test_case_id=test_case_id,
            input_hash=hashlib.sha256(json.dumps(input_data, sort_keys=True).encode()).hexdigest()[:16],
        )
        
        return self.set(key, result, ttl)
    
    def get_cached_evaluation_result(
        self,
        prompt_version_id: int,
        test_case_id: int,
        input_data: Dict[str, Any],
    ) -> Optional[Any]:
        """
        Get cached evaluation result.
        
        Args:
            prompt_version_id: Prompt version ID
            test_case_id: Test case ID
            input_data: Input data
            
        Returns:
            Cached result or None
        """
        key = self._generate_key(
            "eval",
            prompt_version_id=prompt_version_id,
            test_case_id=test_case_id,
            input_hash=hashlib.sha256(json.dumps(input_data, sort_keys=True).encode()).hexdigest()[:16],
        )
        
        return self.get(key)
    
    def invalidate_prompt_version(self, prompt_version_id: int) -> int:
        """
        Invalidate all cache entries for a prompt version.
        
        Args:
            prompt_version_id: Prompt version ID
            
        Returns:
            Number of keys deleted
        """
        if not self.enabled:
            return 0
        
        try:
            pattern = f"promptopt:eval|prompt_version_id:{prompt_version_id}*"
            keys = self.redis_client.keys(pattern)
            if keys:
                return self.redis_client.delete(*keys)
        except Exception as e:
            logger.warning("Cache invalidation failed", error=str(e))
        
        return 0

