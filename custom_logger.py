"""
Custom Logger Class
"""
import logging
import json
import sys
from datetime import datetime, timezone
from typing import Any, Dict, Optional
from contextvars import ContextVar

# ContextVar to store the current request's logger
_current_logger: ContextVar[Optional['CustomLogger']] = ContextVar('current_logger', default=None)
_default_logger: Optional['CustomLogger'] = None


class StructuredJsonFormatter(logging.Formatter):
    """Custom JSON formatter for structured logs"""

    def format(self, record: logging.LogRecord) -> str:
        """Format log record as JSON string."""
        log_data = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "message": record.getMessage(),
        }

        # Add exception information if present
        if record.exc_info:
            log_data["error"] = {
                "type": record.exc_info[0].__name__ if record.exc_info[0] else None,
                "message": str(record.exc_info[1]) if record.exc_info[1] else None,
                "stack_trace": self.formatException(record.exc_info),
                "module": record.module,
                "function": record.funcName,
                "line": record.lineno,
            }

        # Merge custom dimensions directly into log_data
        if hasattr(record, 'custom_dimensions'):
            log_data.update(record.custom_dimensions)

        return json.dumps(log_data, default=str)


class CustomLogger:
    """
    Simple custom logger with request context and extra data support
    """

    def __init__(self, **context):
        """
        Initialize logger with request context variables.
        """

        self.context = context
        self.extra_data: Dict[str, Any] = {}

        # Create Python logger
        self.logger = logging.getLogger()
        self.logger.setLevel(logging.INFO)
        self.logger.propagate = False

        # Add console handler with JSON formatting if not already present
        if not self.logger.handlers:
            console_handler = logging.StreamHandler(sys.stdout)
            console_handler.setLevel(logging.INFO)
            console_handler.setFormatter(StructuredJsonFormatter())
            self.logger.addHandler(console_handler)

        # Store this logger in the ContextVar
        _current_logger.set(self)

    def info(self, message: str, **extra_data) -> None:
        """
        Log info message with context + extra data
        """

        custom_dimensions = {
            **self.context,
            **extra_data
        }

        self.logger.info(
            message,
            extra={'custom_dimensions': custom_dimensions}
        )

    def error(self, message: str, exc_info: bool = False, **extra_data) -> None:
        """
        Log error message with context + extra data
        """
        custom_dimensions = {
            **self.context,
            **extra_data
        }

        self.logger.error(
            message,
            exc_info=exc_info,
            extra={'custom_dimensions': custom_dimensions}
        )

    def warning(self, message: str, **extra_data) -> None:
        """
        Log warning message with context + extra data
        """
        custom_dimensions = {
            **self.context,
            **extra_data
        }

        self.logger.warning(
            message,
            extra={'custom_dimensions': custom_dimensions}
        )

    def debug(self, message: str, **extra_data) -> None:
        """
        Log debug message with context + extra data
        """
        custom_dimensions = {
            **self.context,
            **extra_data
        }

        self.logger.debug(
            message,
            extra={'custom_dimensions': custom_dimensions}
        )

    def critical(self, message: str, **extra_data) -> None:
        """
        Log critical message with context + extra data
        """
        custom_dimensions = {
            **self.context,
            **extra_data
        }

        self.logger.critical(
            message,
            extra={'custom_dimensions': custom_dimensions}
        )


def get_logger() -> Optional[CustomLogger]:
    """
    Get the current request's logger from ContextVar.
    """
    logger = _current_logger.get()

    if logger is not None:
        return logger

    # default logger
    global _default_logger
    if _default_logger is None:
        _default_logger = CustomLogger(
            source="default",
            context="no_request_context"
        )

    return _default_logger


def clear_logger() -> None:
    """
    Clear the current logger from ContextVar (call after request completes).
    """
    _current_logger.set(None)