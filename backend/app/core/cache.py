"""Redis caching service for high-performance data caching."""
import json
import redis
from typing import Optional, Any, Callable
from functools import wraps
import hashlib
from datetime import timedelta
from .config import settings


class CacheService:
    """Redis-based caching service with fallback to in-memory cache."""
    
    def __init__(self):
        try:
            self.redis_client = redis.Redis(
                host=getattr(settings, 'REDIS_HOST', 'localhost'),
                port=getattr(settings, 'REDIS_PORT', 6379),
                db=getattr(settings, 'REDIS_DB', 0),
                decode_responses=True,
                socket_connect_timeout=2,
                socket_timeout=2,
            )
            # Test connection
            self.redis_client.ping()
            self.enabled = True
            print("✅ Redis cache connected")
        except (redis.ConnectionError, redis.TimeoutError, Exception) as e:
            print(f"⚠️  Redis unavailable, caching disabled: {e}")
            self.redis_client = None
            self.enabled = False
            # Fallback to in-memory dict (not recommended for production)
            self._memory_cache = {}
    
    def _generate_key(self, prefix: str, *args, **kwargs) -> str:
        """Generate cache key from prefix and arguments."""
        key_data = f"{prefix}:{args}:{sorted(kwargs.items())}"
        key_hash = hashlib.md5(key_data.encode()).hexdigest()
        return f"cache:{prefix}:{key_hash}"
    
    def get(self, key: str) -> Optional[Any]:
        """Get value from cache."""
        if not self.enabled:
            return self._memory_cache.get(key) if hasattr(self, '_memory_cache') else None
        
        try:
            value = self.redis_client.get(key)
            if value:
                return json.loads(value)
            return None
        except Exception as e:
            print(f"Cache get error: {e}")
            return None
    
    def set(self, key: str, value: Any, ttl: int = 300) -> bool:
        """
        Set value in cache with TTL (time to live) in seconds.
        
        Args:
            key: Cache key
            value: Value to cache (must be JSON serializable)
            ttl: Time to live in seconds (default: 5 minutes)
        """
        if not self.enabled:
            if hasattr(self, '_memory_cache'):
                self._memory_cache[key] = value
            return False
        
        try:
            serialized = json.dumps(value, default=str)
            self.redis_client.setex(key, ttl, serialized)
            return True
        except Exception as e:
            print(f"Cache set error: {e}")
            return False
    
    def delete(self, key: str) -> bool:
        """Delete key from cache."""
        if not self.enabled:
            if hasattr(self, '_memory_cache'):
                self._memory_cache.pop(key, None)
            return False
        
        try:
            self.redis_client.delete(key)
            return True
        except Exception as e:
            print(f"Cache delete error: {e}")
            return False
    
    def delete_pattern(self, pattern: str) -> int:
        """Delete all keys matching pattern."""
        if not self.enabled:
            return 0
        
        try:
            keys = self.redis_client.keys(pattern)
            if keys:
                return self.redis_client.delete(*keys)
            return 0
        except Exception as e:
            print(f"Cache delete pattern error: {e}")
            return 0
    
    def clear_all(self) -> bool:
        """Clear all cache (use with caution)."""
        if not self.enabled:
            if hasattr(self, '_memory_cache'):
                self._memory_cache.clear()
            return False
        
        try:
            self.redis_client.flushdb()
            return True
        except Exception as e:
            print(f"Cache clear error: {e}")
            return False


# Global cache instance
cache = CacheService()


def cached(prefix: str, ttl: int = 300):
    """
    Decorator to cache function results.
    
    Usage:
        @cached("leads_list", ttl=60)
        def get_leads(tenant_id: int):
            # expensive operation
            return leads
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            # Generate cache key
            cache_key = cache._generate_key(prefix, *args, **kwargs)
            
            # Try to get from cache
            cached_value = cache.get(cache_key)
            if cached_value is not None:
                return cached_value
            
            # Execute function
            result = await func(*args, **kwargs)
            
            # Store in cache
            cache.set(cache_key, result, ttl=ttl)
            
            return result
        
        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            # Generate cache key
            cache_key = cache._generate_key(prefix, *args, **kwargs)
            
            # Try to get from cache
            cached_value = cache.get(cache_key)
            if cached_value is not None:
                return cached_value
            
            # Execute function
            result = func(*args, **kwargs)
            
            # Store in cache
            cache.set(cache_key, result, ttl=ttl)
            
            return result
        
        # Return appropriate wrapper based on function type
        import inspect
        if inspect.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator


# Cache key patterns for invalidation
class CacheKeys:
    """Predefined cache key patterns."""
    LEADS_LIST = "leads:list:*"
    LEAD_DETAIL = "leads:detail:{id}"
    ANALYTICS = "analytics:*"
    AI_RESPONSE = "ai:response:*"
    PLATFORM_SEARCH = "platform:search:*"
    SCRAPER_LIST = "scrapers:list:*"
    USER_DATA = "user:{id}:*"
    TENANT_DATA = "tenant:{id}:*"
