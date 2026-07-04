"""
Security Middleware
===================
Security headers, rate limiting, and request validation.
"""

from fastapi import Request, HTTPException, status
from typing import Callable
import secrets
import time
import os
from collections import defaultdict
from threading import Lock

# Rate limiter (in-memory, production should use Redis)
class RateLimiter:
    """Simple in-memory rate limiter."""
    
    def __init__(self, requests: int = 100, window: int = 60):
        self.requests = requests
        self.window = window
        self.clients = defaultdict(list)
        self.lock = Lock()
    
    def is_allowed(self, client_id: str) -> bool:
        """Check if client is allowed to make request."""
        now = time.time()
        
        with self.lock:
            # Remove old requests outside window
            self.clients[client_id] = [
                timestamp for timestamp in self.clients[client_id]
                if now - timestamp < self.window
            ]
            
            # Check if under limit
            if len(self.clients[client_id]) >= self.requests:
                return False
            
            # Add current request
            self.clients[client_id].append(now)
            return True

# Global rate limiter
rate_limiter = RateLimiter(
    requests=int(os.getenv("RATE_LIMIT_REQUESTS", "100")),
    window=int(os.getenv("RATE_LIMIT_PERIOD", "60"))
)

# Security headers
SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "X-XSS-Protection": "1; mode=block",
    "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "geolocation=(), microphone=(), camera=()",
}

async def security_headers_middleware(request: Request, call_next: Callable):
    """Add security headers to all responses."""
    response = await call_next(request)
    for header, value in SECURITY_HEADERS.items():
        response.headers[header] = value
    return response

async def rate_limit_middleware(request: Request, call_next: Callable):
    """Apply rate limiting to all requests."""
    client_id = request.client.host if request.client else "unknown"
    
    if not rate_limiter.is_allowed(client_id):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded"
        )
    
    return await call_next(request)

async def validate_content_type(request: Request, call_next: Callable):
    """Validate content-type for POST/PUT/PATCH requests."""
    if request.method in ["POST", "PUT", "PATCH"]:
        content_type = request.headers.get("content-type", "")
        if "application/json" not in content_type and "multipart/form-data" not in content_type:
            raise HTTPException(
                status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                detail="Unsupported Media Type. Use application/json or multipart/form-data"
            )
    return await call_next(request)

def generate_csrf_token() -> str:
    """Generate a secure CSRF token."""
    return secrets.token_urlsafe(32)

def verify_csrf_token(token: str, stored_token: str) -> bool:
    """Verify CSRF token."""
    return secrets.compare_digest(token, stored_token)
