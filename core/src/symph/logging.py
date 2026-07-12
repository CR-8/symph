from __future__ import annotations

import logging
import sys

from symph.config.settings import SymphConfig


def setup_logging(cfg: SymphConfig) -> None:
    level = cfg.logging.level.upper()
    fmt = cfg.logging.format

    logging.root.setLevel(getattr(logging, level, logging.INFO))
    logging.root.handlers.clear()

    if fmt == "json":
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(_JsonFormatter())
    else:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(
            logging.Formatter(
                "%(asctime)s [%(levelname)s] %(name)s: %(message)s",
                datefmt="%Y-%m-%d %H:%M:%S",
            )
        )

    logging.root.addHandler(handler)

    if cfg.logging.file:
        file_handler = logging.FileHandler(cfg.logging.file)
        file_handler.setFormatter(
            logging.Formatter(
                "%(asctime)s [%(levelname)s] %(name)s: %(message)s",
            )
        )
        logging.root.addHandler(file_handler)

    uvicorn_logger = logging.getLogger("uvicorn")
    uvicorn_logger.handlers.clear()
    uvicorn_logger.propagate = True


class _JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        import json as json_module

        log_entry = {
            "timestamp": self.formatTime(record),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if record.exc_info and record.exc_info[0]:
            log_entry["exception"] = self.formatException(record.exc_info)
        return json_module.dumps(log_entry)
