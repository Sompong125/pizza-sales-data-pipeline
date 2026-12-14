"""Set up logging: messages go to the screen and to logs/pipeline.log."""
import logging
from pathlib import Path

LOG_PATH = Path("logs/pipeline.log")


def get_logger():
    logger = logging.getLogger("pipeline")
    if logger.handlers:  # already set up
        return logger

    LOG_PATH.parent.mkdir(exist_ok=True)
    formatter = logging.Formatter("%(asctime)s %(levelname)-7s %(message)s", "%Y-%m-%d %H:%M:%S")

    to_screen = logging.StreamHandler()
    to_file = logging.FileHandler(LOG_PATH, encoding="utf-8")
    for handler in (to_screen, to_file):
        handler.setFormatter(formatter)
        logger.addHandler(handler)

    logger.setLevel(logging.INFO)
    return logger
