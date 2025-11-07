from __future__ import annotations

from pybreaker import CircuitBreaker

from .logging_config import get_logger

logger = get_logger(__name__)

CIRCUIT_BREAKER_FAIL_MAX = 5
CIRCUIT_BREAKER_RESET_TIMEOUT = 60 


class _CircuitBreakerLogger:

    def state_change(self, cb, old_state, new_state):
        logger.warning(
            f"Circuit breaker '{cb.name}': {old_state.name} -> {new_state.name}"
        )
    
    def before_call(self, cb, func, *args, **kwargs):
        pass
    
    def success(self, cb):
        pass
    
    def failure(self, cb, exc):
        logger.error(f"Circuit breaker '{cb.name}' detected failure: {exc}")


activemq_circuit_breaker = CircuitBreaker(
    fail_max=CIRCUIT_BREAKER_FAIL_MAX,
    reset_timeout=CIRCUIT_BREAKER_RESET_TIMEOUT,
    name="activemq_breaker",
    listeners=[_CircuitBreakerLogger()],
)

