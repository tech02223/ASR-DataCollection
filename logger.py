"""
Centralized logging configuration with Graylog support.
"""

import logging
import os
import socket

import graypy


def get_logger(name: str = __name__) -> logging.Logger:
    """
    Get a configured logger instance with Graylog handler.

    Args:
        name: Logger name (typically __name__ of the calling module)

    Returns:
        Configured logger instance
    """
    # Get environment variables
    ENV = os.getenv("ENV")
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
    LOG_FACILITY_NAME = os.getenv("LOG_FACILITY_NAME", "kriah-audio-helper")
    GRAYLOG_URL = os.getenv("GRAYLOG_URL", "logs.bitbean.com")
    GRAYLOG_PORT_STRING = os.getenv("GRAYLOG_PORT", "12201")

    # Validate required fields
    if not ENV:
        raise ValueError("Missing ENV required field")

    # Parse port
    try:
        port = int(GRAYLOG_PORT_STRING)
    except ValueError:
        raise ValueError(f"Invalid GRAYLOG_PORT: {GRAYLOG_PORT_STRING}")

    # Create logger
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, LOG_LEVEL, logging.INFO))

    # Avoid adding duplicate handlers
    if logger.handlers:
        return logger

    # Console handler for local development
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.DEBUG)
    console_formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)

    # Graylog handler (only add if not in local development or if explicitly enabled)
    if ENV != "development" or os.getenv("ENABLE_GRAYLOG") == "true":
        try:
            graylog_handler = graypy.GELFUDPHandler(
                host=GRAYLOG_URL,
                port=port,
                debugging_fields=False,
                localname=socket.gethostname(),
                facility=LOG_FACILITY_NAME,
            )

            # Add static metadata
            graylog_handler.add_static_field("environment", ENV)
            graylog_handler.add_static_field("service", "audio-helper")
            graylog_handler.add_static_field("component", "backend")

            logger.addHandler(graylog_handler)
            logger.info(
                f"Graylog handler initialized: {GRAYLOG_URL}:{port} "
                f"(facility: {LOG_FACILITY_NAME}, env: {ENV})"
            )
        except Exception as e:
            logger.warning(f"Failed to initialize Graylog handler: {e}")

    return logger


def add_static_fields(record: logging.LogRecord, env: str) -> bool:
    """
    Add static fields to log records.

    Args:
        record: The log record to modify
        env: Environment name

    Returns:
        True to allow the record to be logged
    """
    record.env = env
    return True


# Create a default logger instance
