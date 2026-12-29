"""Structured logging configuration for the FastAPI backend."""

import logging
import sys


def configure_logging(level: str = "INFO") -> None:
    """Configure root and application loggers with consistent structured format."""
    log_level = getattr(logging, level.upper(), logging.INFO)
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(
        logging.Formatter(
            fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
            datefmt="%Y-%m-%dT%H:%M:%S%z",
        )
    )

    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)
    root_logger.handlers.clear()
    root_logger.addHandler(handler)

    # Reduce overly noisy third-party loggers while preserving request info
    logging.getLogger("uvicorn.access").setLevel(log_level)
