"""Domain models, supported values, and application exceptions."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from enum import Enum


class TopicCategory(str, Enum):
    """Supported preparation topic categories."""

    DSA = "DSA"
    APTITUDE = "Aptitude"
    CORE_CS = "Core CS"
    HR = "HR"
    PROJECTS = "Projects"


class TopicStatus(str, Enum):
    """Supported topic progress states."""

    NOT_STARTED = "Not Started"
    IN_PROGRESS = "In Progress"
    COMPLETED = "Completed"


class ApplicationStage(str, Enum):
    """Supported company application stages."""

    APPLIED = "Applied"
    TEST = "Test"
    TECHNICAL = "Technical"
    HR = "HR"
    OFFER = "Offer"
    REJECTED = "Rejected"


class TrackerError(Exception):
    """Base exception for expected tracker errors."""


class ValidationError(TrackerError):
    """Raised when user-provided data is invalid."""


class NotFoundError(TrackerError):
    """Raised when a requested tracker record does not exist."""


class StorageError(TrackerError):
    """Raised when SQLite cannot complete a requested operation."""


class ExportError(TrackerError):
    """Raised when a CSV report cannot be written."""


@dataclass(frozen=True)
class Topic:
    """A preparation topic and its current status."""

    id: int
    name: str
    category: TopicCategory
    status: TopicStatus
    created_at: str
    updated_at: str


@dataclass(frozen=True)
class StudyLog:
    """Study time recorded on a calendar date."""

    id: int
    study_date: date
    hours: float
    category: TopicCategory | None
    note: str | None


@dataclass(frozen=True)
class MockTest:
    """A mock test result recorded as a percentage."""

    id: int
    test_date: date
    name: str
    score: float


@dataclass(frozen=True)
class Application:
    """A company application and its current interview stage."""

    id: int
    company: str
    role: str
    applied_date: date
    stage: ApplicationStage
    note: str | None


@dataclass(frozen=True)
class WeeklyGoal:
    """A weekly study-hours target for a Monday-starting week."""

    id: int
    week_start: date
    target_hours: float


@dataclass(frozen=True)
class Dashboard:
    """Aggregated progress values for a single calendar week."""

    week_start: date
    week_end: date
    completed_topics: int
    total_topics: int
    completion_percentage: float
    weekly_hours: float
    weekly_goal: float | None
    average_mock_score: float
    application_pipeline: dict[ApplicationStage, int]
