from __future__ import annotations

from functools import wraps
from typing import Any, Callable

from flask import request

from .config import load_config
from .exceptions import AuthenticationError
from .logging_config import get_logger

logger = get_logger(__name__)

#WSO2 does not send X-API-Key header, so we don't use this
#It is impossible for me to set this in WSO2 mediation policy, it does not work
def requires_auth(func: Callable[..., Any]) -> Callable[..., Any]:
    """
    Validate backend API key sent by WSO2.
    
    WSO2 adds X-API-Key header via mediation policy.
    This provides second layer of security beyond OAuth2.

    """
    @wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        config = load_config()
        
        if not config.auth_enabled:
            logger.debug("Auth disabled - allowing request")
            return func(*args, **kwargs)
        
        api_key = request.headers.get("X-API-Key")
        
        if not api_key:
            logger.warning(f"Missing API key - {request.method} {request.path}")
            raise AuthenticationError(
                "Missing API key. WSO2 should add X-API-Key header."
            )
        
        if api_key != config.api_key:
            logger.warning(f"Invalid API key - {request.method} {request.path}")
            raise AuthenticationError("Invalid API key")
        
        logger.debug(f"Auth successful - {request.method} {request.path}")
        
        return func(*args, **kwargs)
    
    return wrapper

