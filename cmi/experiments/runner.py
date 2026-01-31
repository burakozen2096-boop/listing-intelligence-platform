"""Experiment execution and logging framework.

Runs experiments with logging and generates markdown reports.
"""

import json
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import UUID

from cmi.config import get_settings
from cmi.experiments.randomizer import ProfileRandomizer, RandomizedProfile
from cmi.ingest.dataset import run_dataset_ingestion

logger = logging.getLogger(__name__)


@dataclass
class ExperimentResult:
    """Result of an experiment run."""
    
    experiment_id: str
    seed: int | None
    mode: str  # "dataset", "demo", "live"
    started_at: datetime
    completed_at: datetime | None = None
    run_id: str | None = None
    event_count: int = 0
    status: str = "pending"
    error_message: str | None = None
    effective_params: dict = field(default_factory=dict)
    metrics: dict = field(default_factory=dict)
    
    @property
    def duration_seconds(self) -> float | None:
        if self.completed_at and self.started_at:
            return (self.completed_at - self.started_at).total_seconds()
        return None
    
    def to_dict(self) -> dict:
        return {
            "experiment_id": self.experiment_id,
            "seed": self.seed,
            "mode": self.mode,
            "started_at": self.started_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "run_id": self.run_id,
            "event_count": self.event_count,
            "status": self.status,
            "duration_seconds": self.duration_seconds,
            "error_message": self.error_message,
            "effective_params": self.effective_params,
            "metrics": self.metrics,
        }


class ExperimentRunner:
    """Runs and logs experiments."""
    
    def __init__(self):
        self.reports_dir = get_settings().project_root / "reports" / "experiments"
        self.reports_dir.mkdir(parents=True, exist_ok=True)
        self.randomizer = ProfileRandomizer()
    
    def run_dataset_experiment(
        self,
        dataset_path: str | Path,
        seed: int | None = None,
        limit: int | None = None,
    ) -> ExperimentResult:
        """Run an experiment using local dataset.
        
        Args:
            dataset_path: Path to the dataset file.
            seed: Random seed for experiment tracking.
            limit: Maximum records to ingest.
        
        Returns:
            ExperimentResult with run details.
        """
        now = datetime.now(timezone.utc)
        experiment_id = now.strftime("%Y%m%d_%H%M%S")
        if seed is not None:
            experiment_id += f"_seed_{seed}"
        
        result = ExperimentResult(
            experiment_id=experiment_id,
            seed=seed,
            mode="dataset",
            started_at=now,
            effective_params={
                "dataset_path": str(dataset_path),
                "limit": limit,
            },
        )
        
        try:
            ingestion_result = run_dataset_ingestion(
                path=dataset_path,
                domain="experiment",
                entity_type="housing_sale",
                limit=limit,
            )
            
            result.completed_at = datetime.now(timezone.utc)
            result.run_id = ingestion_result["run_id"]
            result.event_count = ingestion_result["event_count"]
            result.status = "completed"
            result.metrics = {
                "records_ingested": ingestion_result["event_count"],
                "source_file": ingestion_result["source_file"],
            }
            
        except Exception as e:
            result.completed_at = datetime.now(timezone.utc)
            result.status = "failed"
            result.error_message = str(e)
            logger.exception(f"Experiment {experiment_id} failed")
        
        # Generate and save report
        self._save_report(result)
        
        return result
    
    def run_randomized_experiment(
        self,
        seed: int | None = None,
        dataset_path: str | Path | None = None,
        limit: int | None = None,
    ) -> ExperimentResult:
        """Run a randomized experiment.
        
        Generates random parameters from seed, then runs dataset ingestion.
        
        Args:
            seed: Random seed for reproducibility.
            dataset_path: Path to dataset file.
            limit: Override max records.
        
        Returns:
            ExperimentResult with run details.
        """
        # Generate randomized profile
        randomized = self.randomizer.generate(seed=seed)
        
        now = datetime.now(timezone.utc)
        experiment_id = now.strftime("%Y%m%d_%H%M%S") + f"_seed_{randomized.seed}"
        
        result = ExperimentResult(
            experiment_id=experiment_id,
            seed=randomized.seed,
            mode="randomized",
            started_at=now,
            effective_params={
                "districts": randomized.districts,
                "price_min": randomized.price_min,
                "price_max": randomized.price_max,
                "room_count_min": randomized.room_count_min,
                "room_count_max": randomized.room_count_max,
                "max_listings": limit or randomized.max_listings,
                "max_pages": randomized.max_pages,
                "dataset_path": str(dataset_path) if dataset_path else None,
            },
        )
        
        if dataset_path:
            # Use dataset ingestion with randomized limit
            try:
                ingestion_result = run_dataset_ingestion(
                    path=dataset_path,
                    domain="experiment",
                    entity_type="housing_sale",
                    limit=limit or randomized.max_listings,
                )
                
                result.completed_at = datetime.now(timezone.utc)
                result.run_id = ingestion_result["run_id"]
                result.event_count = ingestion_result["event_count"]
                result.status = "completed"
                result.metrics = {
                    "records_ingested": ingestion_result["event_count"],
                    "source_file": ingestion_result["source_file"],
                }
                
            except Exception as e:
                result.completed_at = datetime.now(timezone.utc)
                result.status = "failed"
                result.error_message = str(e)
        else:
            # Dry run - just record the parameters
            result.completed_at = datetime.now(timezone.utc)
            result.status = "dry_run"
            result.metrics = {"note": "No dataset provided; parameters recorded only"}
        
        # Generate and save report
        self._save_report(result)
        
        return result
    
    def _save_report(self, result: ExperimentResult) -> Path:
        """Save experiment result as markdown report."""
        filename = f"{result.experiment_id}.md"
        filepath = self.reports_dir / filename
        
        content = self._generate_markdown(result)
        filepath.write_text(content, encoding="utf-8")
        
        logger.info(f"Saved experiment report: {filepath}")
        return filepath
    
    def _generate_markdown(self, result: ExperimentResult) -> str:
        """Generate markdown content for experiment report."""
        lines = [
            f"# Experiment Report: {result.experiment_id}",
            "",
            f"**Generated**: {datetime.now(timezone.utc).isoformat()}",
            "",
            "---",
            "",
            "## Summary",
            "",
            f"| Field | Value |",
            f"|-------|-------|",
            f"| Experiment ID | `{result.experiment_id}` |",
            f"| Mode | {result.mode} |",
            f"| Seed | {result.seed or 'N/A'} |",
            f"| Status | **{result.status.upper()}** |",
            f"| Run ID | `{result.run_id or 'N/A'}` |",
            f"| Events Ingested | {result.event_count} |",
            f"| Duration | {result.duration_seconds:.2f}s |" if result.duration_seconds else "| Duration | N/A |",
            "",
        ]
        
        if result.error_message:
            lines.extend([
                "## Error",
                "",
                f"```",
                result.error_message,
                f"```",
                "",
            ])
        
        lines.extend([
            "## Effective Parameters",
            "",
            "```json",
            json.dumps(result.effective_params, indent=2, ensure_ascii=False),
            "```",
            "",
        ])
        
        if result.metrics:
            lines.extend([
                "## Metrics",
                "",
                "```json",
                json.dumps(result.metrics, indent=2, ensure_ascii=False),
                "```",
                "",
            ])
        
        lines.extend([
            "---",
            "",
            "## Reproducibility",
            "",
            "To reproduce this experiment:",
            "",
            f"```bash",
        ])
        
        if result.mode == "dataset":
            path = result.effective_params.get("dataset_path", "tests/fixtures/housing_sample.json")
            limit = result.effective_params.get("limit", "")
            limit_arg = f" --limit {limit}" if limit else ""
            lines.append(f"cmi ingest dataset --path {path}{limit_arg}")
        elif result.mode == "randomized" and result.seed:
            lines.append(f"cmi experiments run --seed {result.seed} --mode dataset")
        
        lines.extend([
            "```",
            "",
        ])
        
        return "\n".join(lines)
    
    def list_reports(self, limit: int = 20) -> list[Path]:
        """List recent experiment reports."""
        reports = sorted(self.reports_dir.glob("*.md"), reverse=True)
        return reports[:limit]
