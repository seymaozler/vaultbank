import sys

from loguru import logger

from backend.app.core.config import settings

LOG_DIR = "backend/app/logs"

# Remove loguru's default stderr handler so we fully control
# the sinks below instead of double-logging.
logger.remove()

# Console sink — human-readable, useful while developing locally.
logger.add(
    sys.stdout,
    level="DEBUG" if settings.DEBUG else "INFO",
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
    "<level>{level: <8}</level> | "
    "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - "
    "<level>{message}</level>",
)

# Debug file sink — everything, for tracing the full request flow.
logger.add(
    f"{LOG_DIR}/debug.log",
    level="DEBUG",
    rotation="10 MB",
    retention="7 days",
    compression="zip",
    enqueue=True,
)
# Error file sink — only warnings and above, so incidents are easy to find.
logger.add(
    f"{LOG_DIR}/error.log",
    level="WARNING",
    rotation="10 MB",
    retention="30 days",
    compression="zip",
    enqueue=True,
)


def get_logger(name: str):
    return logger.bind(name=name)
