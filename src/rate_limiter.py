import time
from fastapi import HTTPException, Request, status
import logging

logger = logging.getLogger(__name__)

class RateLimiter:
    def __init__(self, max_requests: int = 100, window_seconds: int = 60, redis_client=None):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.redis = redis_client
        self._local_cache = {} # Fallback

    def check_rate_limit(self, client_ip: str) -> bool:
        if self.redis:
            try:
                key = f"rate_limit:{client_ip}"
                current = self.redis.get(key)
                if current and int(current) >= self.max_requests:
                    return False
                pipe = self.redis.pipeline()
                pipe.incr(key, 1)
                pipe.expire(key, self.window_seconds)
                pipe.execute()
                return True
            except Exception as e:
                logger.warning(f"Redis error: {e}, falling back to local cache")

        # Local fallback
        current_time = time.time()
        if client_ip not in self._local_cache:
            self._local_cache[client_ip] = []
        
        # Clean old reqs
        self._local_cache[client_ip] = [t for t in self._local_cache[client_ip] 
                                      if current_time - t < self.window_seconds]
        
        if len(self._local_cache[client_ip]) >= self.max_requests:
            return False
            
        self._local_cache[client_ip].append(current_time)
        return True

async def rate_limit_middleware(request: Request):
    # Setup dummy limiter for example if not initialized in app
    limiter = getattr(request.app.state, "rate_limiter", RateLimiter())
    client_ip = request.client.host
    if not limiter.check_rate_limit(client_ip):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Please try again later."
        )
