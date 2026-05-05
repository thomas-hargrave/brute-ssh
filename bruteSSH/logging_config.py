import logging
from typing import Optional

LOG_FORMATTER = logging.Formatter('%(asctime)s [%(levelname)7s] %(message)s')


def configure_logger(name: str = __name__, level: int = logging.WARNING, logfile: Optional[str] = None) -> logging.Logger:
    logger = logging.getLogger(name)
    logger.setLevel(level)
    logging.getLogger("paramiko").setLevel(logging.CRITICAL)

    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(LOG_FORMATTER)
        logger.addHandler(handler)

    if logfile:
        fh = logging.FileHandler(logfile)
        fh.setFormatter(LOG_FORMATTER)
        logger.addHandler(fh)

    return logger
