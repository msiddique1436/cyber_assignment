"""Logging utilities for the security assessment system."""

import logging
import sys
from pathlib import Path
from datetime import datetime
from typing import Optional


def setup_logging(
    log_level: str = "INFO",
    log_file: Optional[str] = None,
    log_format: Optional[str] = None,
) -> logging.Logger:
    """
    Set up logging configuration.

    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_file: Optional file path for log output
        log_format: Optional custom log format

    Returns:
        Configured logger
    """
    # Default format if not provided
    if log_format is None:
        log_format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

    # Create logger
    logger = logging.getLogger("security_assessment")
    logger.setLevel(getattr(logging, log_level.upper()))

    # Remove existing handlers to avoid duplicates
    logger.handlers = []

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(getattr(logging, log_level.upper()))
    console_formatter = logging.Formatter(log_format)
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)

    # File handler (if specified)
    if log_file:
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(getattr(logging, log_level.upper()))
        file_formatter = logging.Formatter(log_format)
        file_handler.setFormatter(file_formatter)
        logger.addHandler(file_handler)

    return logger


def create_session_log_file() -> str:
    """
    Create a timestamped log file for the current session.

    Returns:
        Path to the log file
    """
    # Create logs directory if it doesn't exist
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)

    # Create timestamped filename
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = log_dir / f"assessment_{timestamp}.log"

    return str(log_file)


def log_assessment_start(logger: logging.Logger, objective: str, config: dict) -> None:
    """
    Log the start of an assessment.

    Args:
        logger: Logger instance
        objective: Assessment objective
        config: Configuration dictionary
    """
    logger.info("=" * 60)
    logger.info("SECURITY ASSESSMENT STARTED")
    logger.info("=" * 60)
    logger.info(f"Objective: {objective}")
    logger.info(f"Max Iterations: {config.get('max_iterations', 50)}")
    logger.info(f"Token Budget: {config.get('token_budget', 4096)}")
    logger.info(f"Model: {config.get('model_name', 'gpt-4o-mini')}")
    logger.info("=" * 60)


def log_assessment_end(logger: logging.Logger, final_state: dict) -> None:
    """
    Log the end of an assessment.

    Args:
        logger: Logger instance
        final_state: Final assessment state
    """
    logger.info("=" * 60)
    logger.info("SECURITY ASSESSMENT COMPLETED")
    logger.info("=" * 60)
    logger.info(f"Total Iterations: {final_state.get('iteration_count', 0)}")
    logger.info(f"Tasks Completed: {len(final_state.get('completed_items', []))}")
    logger.info(f"Vulnerabilities Found: {len(final_state.get('vulnerabilities', []))}")
    logger.info(f"Token Usage: {final_state.get('token_usage', {}).get('total', 0)}")
    logger.info("=" * 60)


def log_vulnerability(logger: logging.Logger, vulnerability: dict) -> None:
    """
    Log a discovered vulnerability.

    Args:
        logger: Logger instance
        vulnerability: Vulnerability dictionary
    """
    logger.warning(f"[VULNERABILITY] [{vulnerability.get('severity', 'Unknown')}] "
                   f"{vulnerability.get('name', 'Unknown')}: "
                   f"{vulnerability.get('description', 'No description')[:100]}...")


def log_subagent_action(logger: logging.Logger, agent_name: str, action: str, result: str) -> None:
    """
    Log a subagent action.

    Args:
        logger: Logger instance
        agent_name: Name of the subagent
        action: Action performed
        result: Result of the action
    """
    logger.info(f"[{agent_name}] Action: {action}")
    logger.debug(f"[{agent_name}] Result: {result[:200]}..." if len(result) > 200 else f"[{agent_name}] Result: {result}")


class AssessmentLogger:
    """Wrapper class for assessment-specific logging."""

    def __init__(self, log_level: str = "INFO", log_to_file: bool = True):
        """
        Initialize the assessment logger.

        Args:
            log_level: Logging level
            log_to_file: Whether to log to a file
        """
        log_file = create_session_log_file() if log_to_file else None
        self.logger = setup_logging(log_level, log_file)
        self.log_file = log_file

    def start_assessment(self, objective: str, config: dict) -> None:
        """Log assessment start."""
        log_assessment_start(self.logger, objective, config)

    def end_assessment(self, final_state: dict) -> None:
        """Log assessment end."""
        log_assessment_end(self.logger, final_state)

    def vulnerability_found(self, vulnerability: dict) -> None:
        """Log a vulnerability."""
        log_vulnerability(self.logger, vulnerability)

    def subagent_action(self, agent_name: str, action: str, result: str) -> None:
        """Log a subagent action."""
        log_subagent_action(self.logger, agent_name, action, result)

    def info(self, message: str) -> None:
        """Log an info message."""
        self.logger.info(message)

    def warning(self, message: str) -> None:
        """Log a warning message."""
        self.logger.warning(message)

    def error(self, message: str) -> None:
        """Log an error message."""
        self.logger.error(message)

    def debug(self, message: str) -> None:
        """Log a debug message."""
        self.logger.debug(message)