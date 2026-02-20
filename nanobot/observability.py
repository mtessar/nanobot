"""Logfire observability integration.

Optional instrumentation — requires ``pip install nanobot-ai[logfire]``.
When Logfire is not installed or not enabled, ``setup()`` is a safe no-op.
"""

from __future__ import annotations

import os
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from nanobot.config.schema import LogfireConfig

try:
    import logfire as _logfire
except ImportError:
    _logfire = None  # type: ignore[assignment]


def setup(config: LogfireConfig) -> bool:
    """Configure Logfire and instrument LiteLLM.

    Returns True if Logfire was successfully configured.
    """
    if not config.enabled:
        return False

    if _logfire is None:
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

    return True
