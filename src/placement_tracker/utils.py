"""Date, display, and CSV utilities."""

from __future__ import annotations

import csv
from datetime import date, datetime
from pathlib import Path
from typing import Iterable, Mapping

from .models import (
    ApplicationStage,
    Dashboard,
    ExportError,
    ValidationError,
)

CSV_FIELDS = (
    "record_type",
    "id",
    "date",
    "name",
    "category",
    "status",
    "hours",
    "score",
    "company",
    "role",
    "stage",
    "note",
    "week_start",
    "target_hours",
)


def parse_iso_date(value: str | date, field_name: str = "date") -> date:
    """Parse a date or strict ISO date string into a date value."""
    if isinstance(value, date):
        if isinstance(value, datetime):
            raise ValidationError(f"{field_name} must be a date without a time.")
        return value
    if not isinstance(value, str):
        raise ValidationError(f"{field_name} must use YYYY-MM-DD format.")
    try:
        parsed = date.fromisoformat(value)
    except ValueError as exc:
        raise ValidationError(
            f"{field_name} must be a valid date in YYYY-MM-DD format."
        ) from exc
    if parsed.isoformat() != value:
        raise ValidationError(f"{field_name} must use YYYY-MM-DD format.")
    return parsed


def format_dashboard(dashboard: Dashboard) -> str:
    """Format dashboard values for the command-line interface."""
    pipeline = ", ".join(
        f"{stage.value} {dashboard.application_pipeline.get(stage, 0)}"
        for stage in ApplicationStage
    )
    goal = (
        f"{dashboard.weekly_goal:.1f} hours"
        if dashboard.weekly_goal is not None
        else "not set"
    )
    return "\n".join(
        (
            "Progress dashboard",
            (
                f"Topic completion: {dashboard.completion_percentage:.1f}% "
                f"({dashboard.completed_topics}/{dashboard.total_topics})"
            ),
            (
                f"Study hours this week "
                f"({dashboard.week_start.isoformat()} to "
                f"{dashboard.week_end.isoformat()}): "
                f"{dashboard.weekly_hours:.1f}"
            ),
            f"Weekly goal: {goal}",
            f"Average mock score: {dashboard.average_mock_score:.1f}%",
            f"Application pipeline: {pipeline}",
        )
    )


def write_csv_report(
    destination: str | Path,
    rows: Iterable[Mapping[str, object]],
) -> Path:
    """Write report rows to a UTF-8 CSV file and return its path."""
    path = Path(destination).expanduser()
    try:
        with path.open("w", encoding="utf-8", newline="") as output_file:
            writer = csv.DictWriter(output_file, fieldnames=CSV_FIELDS)
            writer.writeheader()
            writer.writerows(rows)
    except (OSError, csv.Error) as exc:
        raise ExportError(f"Unable to write CSV report to '{path}': {exc}") from exc
    return path
