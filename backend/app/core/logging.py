"""
Centralized Logging Foundation Module.

Configures console and rotating file handlers with structured formatters.
Ensures log directories exist before attaching handlers.
"""

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Optional


LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


def setup_logging(
    log_level: str = "INFO",
    log_dir: str = "logs",
    log_file_name: str = "app.log",
    max_bytes: int = 10 * 1024 * 1024,  # 10 MB per log file
    backup_count: int = 5,
) -> logging.Logger:
    """
    Initializes and configures application-wide logging.

    Args:
        log_level: Log level string (DEBUG, INFO, WARNING, ERROR, CRITICAL).
        log_dir: Directory where log files should be stored.
        log_file_name: Name of the primary log file.
        max_bytes: Max size before rotating log file.
        backup_count: Number of rotated log files to preserve.

    Returns:
        Configured root/application logger instance.
    """
    numeric_level = getattr(logging, log_level.upper(), logging.INFO)

    # Automatically create log directory if missing
    log_path = Path(log_dir)
    log_path.mkdir(parents=True, exist_ok=True)
    file_path = log_path / log_file_name

    formatter = logging.Formatter(fmt=LOG_FORMAT, datefmt=DATE_FORMAT)

    # Standard Console Handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(numeric_level)
    console_handler.setFormatter(formatter)

    # Rotating File Handler
    file_handler = RotatingFileHandler(
        filename=file_path,
        maxBytes=max_bytes,
        backupCount=backup_count,
        encoding="utf-8",
    )
    file_handler.setLevel(numeric_level)
    file_handler.setFormatter(formatter)

    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(numeric_level)

    # Avoid duplicate handlers if setup_logging is called multiple times
    root_logger.handlers.clear()
    root_logger.addHandler(console_handler)
    root_logger.addHandler(file_handler)

    logger = logging.getLogger("tenderlens")
    logger.info(f"Logging initialized. Level: {log_level}, File: {file_path}")
    return logger


def get_logger(name: Optional[str] = None) -> logging.Logger:
    """
    Retrieves a logger instance for a given module name.

    Args:
        name: Module or component name. Defaults to root app logger.

    Returns:
        Logger instance.
    """
    if name:
        return logging.getLogger(f"tenderlens.{name}")
    return logging.getLogger("tenderlens")
