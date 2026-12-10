import logging
import sys


def configure_logging(log_level: str = "INFO") -> None:
    """Configure application-wide logging."""

    numeric_level = getattr(logging, log_level.upper(), logging.INFO)

    logging.basicConfig(
        level=numeric_level,
        format=("%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"),
        datefmt="%Y-%m-%d %H:%M:%S",
        stream=sys.stdout,
    )

    # Respect the configured level even if logging was initialized earlier.
    logging.getLogger().setLevel(numeric_level)
