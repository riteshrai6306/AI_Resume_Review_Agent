# generic retry/fallback decorator
import functools
import logging

logger = logging.getLogger("agent")


def with_retry(max_retries: int = 1):
    """Decorator: retries a node function once on failure, logs the error
    into state['errors'] instead of crashing the whole graph."""
    def decorator(fn):
        @functools.wraps(fn)
        def wrapper(state: dict):
            errors = state.get("errors", [])
            for attempt in range(max_retries + 1):
                try:
                    return fn(state)
                except Exception as e:
                    logger.warning(f"{fn.__name__} failed (attempt {attempt + 1}): {e}")
                    if attempt == max_retries:
                        errors.append(f"{fn.__name__}: {str(e)}")
                        state["errors"] = errors
                        return state
        return wrapper
    return decorator