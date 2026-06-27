import logging
import sys


def configure_logging(level: str = "INFO") -> None:
    """Configure structured-enough logging for API and dashboard execution."""

    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        handlers=[logging.StreamHandler(sys.stdout)],
        force=True,
    )
