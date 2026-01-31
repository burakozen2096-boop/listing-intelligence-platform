"""Structured JSON logging for observability."""

import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from cmi.config import get_settings


class StructuredFormatter(logging.Formatter):
    """JSON formatter for structured logging."""
    
    def __init__(self, run_id: str | None = None):
        super().__init__()
        self.run_id = run_id
    
    def format(self, record: logging.LogRecord) -> str:
        """Format log record as JSON."""
        log_data = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "run_id": self.run_id or getattr(record, "run_id", None),
        }
        
        # Add extra fields
        if hasattr(record, "event_type"):
            log_data["event_type"] = record.event_type
        if hasattr(record, "metrics"):
            log_data["metrics"] = record.metrics
        if hasattr(record, "context"):
            log_data["context"] = record.context
        
        # Add exception info if present
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)
        
        return json.dumps(log_data, ensure_ascii=False)


class RunLogger:
    """Logger for a specific ingestion run with file output."""
    
    def __init__(self, run_id: str):
        self.run_id = run_id
        self.log_dir = get_settings().project_root / "logs" / "runs"
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.log_file = self.log_dir / f"{run_id}.jsonl"
        
        # Create file handler
        self.file_handler = logging.FileHandler(
            self.log_file, mode="a", encoding="utf-8"
        )
        self.file_handler.setFormatter(StructuredFormatter(run_id))
        
        # Get root logger for this run
        self.logger = logging.getLogger(f"cmi.run.{run_id}")
        self.logger.addHandler(self.file_handler)
        self.logger.setLevel(logging.DEBUG)
    
    def info(self, message: str, **kwargs: Any) -> None:
        """Log info message."""
        self._log(logging.INFO, message, **kwargs)
    
    def warning(self, message: str, **kwargs: Any) -> None:
        """Log warning message."""
        self._log(logging.WARNING, message, **kwargs)
    
    def error(self, message: str, **kwargs: Any) -> None:
        """Log error message."""
        self._log(logging.ERROR, message, **kwargs)
    
    def debug(self, message: str, **kwargs: Any) -> None:
        """Log debug message."""
        self._log(logging.DEBUG, message, **kwargs)
    
    def _log(self, level: int, message: str, **kwargs: Any) -> None:
        """Internal logging with extra fields."""
        extra = {"run_id": self.run_id}
        extra.update(kwargs)
        self.logger.log(level, message, extra=extra)
    
    def log_event(self, event_type: str, message: str, metrics: dict | None = None) -> None:
        """Log a structured event."""
        record = self.logger.makeRecord(
            self.logger.name,
            logging.INFO,
            "",
            0,
            message,
            (),
            None,
        )
        record.run_id = self.run_id
        record.event_type = event_type
        if metrics:
            record.metrics = metrics
        self.logger.handle(record)
    
    def log_lifecycle(self, event: str, **kwargs: Any) -> None:
        """Log run lifecycle event (start, complete, fail)."""
        self.log_event(
            event_type=f"run_{event}",
            message=f"Run {event}: {self.run_id}",
            metrics=kwargs,
        )
    
    def close(self) -> None:
        """Close the file handler."""
        self.file_handler.close()
        self.logger.removeHandler(self.file_handler)


def get_run_log_path(run_id: str) -> Path:
    """Get the log file path for a run."""
    return get_settings().project_root / "logs" / "runs" / f"{run_id}.jsonl"


def read_run_log(run_id: str) -> list[dict[str, Any]]:
    """Read and parse a run's log file."""
    log_path = get_run_log_path(run_id)
    
    if not log_path.exists():
        return []
    
    logs = []
    with open(log_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    logs.append(json.loads(line))
                except json.JSONDecodeError:
                    pass
    
    return logs


def setup_structured_logging(level: str = "INFO") -> None:
    """Configure structured logging for the application."""
    root_logger = logging.getLogger("cmi")
    root_logger.setLevel(getattr(logging, level.upper()))
    
    # Console handler with structured format
    console_handler = logging.StreamHandler(sys.stderr)
    console_handler.setFormatter(
        logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    )
    root_logger.addHandler(console_handler)
