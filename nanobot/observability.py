"""Logfire observability integration.

Optional instrumentation — requires ``pip install nanobot-ai[logfire]``.
When Logfire is not installed or not enabled, all public functions here are
safe no-ops so the rest of the codebase never needs to guard imports.
"""

from __future__ import annotations

import os
from contextlib import contextmanager
from typing import TYPE_CHECKING, Any, Generator

if TYPE_CHECKING:
    from nanobot.config.schema import LogfireConfig

_logfire_available = False
_configured = False

try:
    import logfire as _logfire

    _logfire_available = True
except ImportError:
    _logfire = None  # type: ignore[assignment]


def setup(config: LogfireConfig) -> bool:
    """Initialise Logfire if enabled and installed.

    Returns True if Logfire was successfully configured.
    """
    global _configured

    if not config.enabled:
        return False

    if not _logfire_available:
        from loguru import logger

        logger.warning(
            "Logfire enabled in config but the package is not installed. "
            "Install with: pip install nanobot-ai[logfire]"
        )
        return False

    # Allow env var to override config token
    token = config.token or os.environ.get("LOGFIRE_TOKEN")
    if token:
        os.environ.setdefault("LOGFIRE_TOKEN", token)

    kwargs: dict[str, Any] = {
        "service_name": config.service_name,
        "send_to_logfire": "if-token-present",
    }
    if config.environment:
        kwargs["environment"] = config.environment

    _logfire.configure(**kwargs)

    # Instrument LiteLLM — captures all LLM calls with prompts, responses, token usage
    try:
        _logfire.instrument_litellm()
    except Exception:
        pass  # extra not installed or version mismatch

    # Instrument httpx — captures outgoing HTTP requests (web_search, web_fetch)
    try:
        _logfire.instrument_httpx()
    except Exception:
        pass

    _configured = True
    return True


def is_active() -> bool:
    """Return True if Logfire instrumentation is active."""
    return _configured


@contextmanager
def span(name: str, **attributes: Any) -> Generator[Any, None, None]:
    """Create a Logfire span, or a no-op context manager if Logfire is inactive."""
    if _configured and _logfire is not None:
        with _logfire.span(name, **attributes) as s:
            yield s
    else:
        yield None


def info(message: str, **kwargs: Any) -> None:
    """Log an info-level message to Logfire."""
    if _configured and _logfire is not None:
        _logfire.info(message, **kwargs)


def warn(message: str, **kwargs: Any) -> None:
    """Log a warning to Logfire."""
    if _configured and _logfire is not None:
        _logfire.warn(message, **kwargs)


def error(message: str, **kwargs: Any) -> None:
    """Log an error to Logfire."""
    if _configured and _logfire is not None:
        _logfire.error(message, **kwargs)
