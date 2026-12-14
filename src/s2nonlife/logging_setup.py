"""Configuration des logs (loguru) : un identifiant d'exécution par arrêté."""

from __future__ import annotations

import sys
import uuid
from pathlib import Path

from loguru import logger


def setup_logging(
    level: str = "INFO", json_format: bool = False, log_dir: Path | None = None
) -> str:
    """Configure loguru et renvoie l'identifiant d'exécution."""
    run_id = uuid.uuid4().hex[:8]
    logger.remove()
    fmt = (
        "<green>{time:HH:mm:ss}</green> | <level>{level: <7}</level> | {extra[run_id]} | {message}"
    )
    logger.configure(extra={"run_id": run_id})
    logger.add(sys.stderr, level=level, serialize=json_format, format=fmt)
    if log_dir is not None:
        log_dir.mkdir(parents=True, exist_ok=True)
        logger.add(log_dir / f"run_{run_id}.jsonl", level="DEBUG", serialize=True)
    return run_id
