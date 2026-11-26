"""Application use cases and business-rule validation."""

from __future__ import annotations

import math
from datetime import date, timedelta
from pathlib import Path
from typing import TypeVar

from .database import Database
from .models import (
    Application,
    ApplicationStage,
    Dashboard,
    MockTest,
    NotFoundError,
    StudyLog,
    Topic,
    TopicCategory,
    TopicStatus,
    ValidationError,
    WeeklyGoal,
)
from .utils import parse_iso_date, write_csv_report

EnumType = TypeVar("EnumType", bound=TopicCategory | TopicStatus | ApplicationStage)


class TrackerService:
    """Validate tracker operations and coordinate database access."""

    def __init__(self, database: Database) -> None:
        """Create a service using the provided persistence gateway."""
        self.database = database

    def add_topic(
        self,
        name: str,
        category: TopicCategory | str,
        status: TopicStatus | str = TopicStatus.NOT_STARTED,
    ) -> Topic:
        """Validate and add a preparation topic."""
        clean_name = self._required_text(name, "Topic name")
        clean_category = self._enum_value(category, TopicCategory, "category")
        clean_status = self._enum_value(status, TopicStatus, "status")
        return self.database.add_topic(clean_name, clean_category, clean_status)

    def list_topics(self) -> list[Topic]:
        """Return all preparation topics."""
        return self.database.list_topics()

    def update_topic(
        self,
        topic_id: int,
        name: str | None = None,
        category: TopicCategory | str | None = None,
        status: TopicStatus | str | None = None,
    ) -> Topic:
        """Update supplied topic fields and return the saved topic."""
        existing = self.database.get_topic(self._positive_id(topic_id, "Topic ID"))
        if existing is None:
            raise NotFoundError(f"Topic ID {topic_id} was not found.")
        if name is None and category is None and status is None:
            raise ValidationError("Provide at least one topic field to update.")
        clean_name = (
            self._required_text(name, "Topic name") if name is not None else existing.name
        )
        clean_category = (
            self._enum_value(category, TopicCategory, "category")
            if category is not None
            else existing.category
        )
        clean_status = (
            self._enum_value(status, TopicStatus, "status")
            if status is not None
            else existing.status
        )
        updated = self.database.update_topic(
            existing.id, clean_name, clean_category, clean_status
        )
        if not updated:
            raise NotFoundError(f"Topic ID {topic_id} was not found.")
        result = self.database.get_topic(existing.id)
        if result is None:
            raise NotFoundError(f"Topic ID {topic_id} was not found.")
        return result

    def delete_topic(self, topic_id: int) -> None:
        """Delete a topic, raising when the ID does not exist."""
        valid_id = self._positive_id(topic_id, "Topic ID")
        if not self.database.delete_topic(valid_id):
            raise NotFoundError(f"Topic ID {valid_id} was not found.")

    def log_study_hours(
        self,
        study_date: str | date,
        hours: float,
        category: TopicCategory | str | None = None,
        note: str | None = None,
    ) -> StudyLog:
        """Validate and persist a study-hours entry."""
        parsed_date = parse_iso_date(study_date, "Study date")
        valid_hours = self._finite_number(hours, "Study hours")
        if valid_hours <= 0:
            raise ValidationError("Study hours must be greater than zero.")
        clean_category = (
            self._enum_value(category, TopicCategory, "category")
            if category is not None and category != ""
            else None
        )
        clean_note = self._optional_text(note)
        return self.database.add_study_log(
            parsed_date, valid_hours, clean_category, clean_note
        )

    def list_study_logs(
        self, start_date: str | date | None = None, end_date: str | date | None = None
    ) -> list[StudyLog]:
        """Return study logs optionally bounded by inclusive ISO dates."""
        parsed_start = (
            parse_iso_date(start_date, "Start date") if start_date is not None else None
        )
        parsed_end = (
            parse_iso_date(end_date, "End date") if end_date is not None else None
        )
        if parsed_start is not None and parsed_end is not None:
            if parsed_start > parsed_end:
                raise ValidationError("Start date must not be after end date.")
        return self.database.list_study_logs(parsed_start, parsed_end)

    def add_mock_test(
        self, test_date: str | date, name: str, score: float
    ) -> MockTest:
        """Validate and record a mock-test score as a percentage."""
        parsed_date = parse_iso_date(test_date, "Test date")
        clean_name = self._required_text(name, "Mock test name")
        valid_score = self._finite_number(score, "Mock test score")
        if not 0 <= valid_score <= 100:
            raise ValidationError("Mock test score must be between 0 and 100.")
        return self.database.add_mock_test(parsed_date, clean_name, valid_score)

    def list_mock_tests(self) -> list[MockTest]:
        """Return all mock-test results."""
        return self.database.list_mock_tests()

    def add_application(
        self,
        company: str,
        role: str,
        applied_date: str | date,
        stage: ApplicationStage | str = ApplicationStage.APPLIED,
        note: str | None = None,
    ) -> Application:
        """Validate and create a company application."""
        clean_company = self._required_text(company, "Company")
        clean_role = self._required_text(role, "Role")
        parsed_date = parse_iso_date(applied_date, "Application date")
        clean_stage = self._enum_value(stage, ApplicationStage, "application stage")
        clean_note = self._optional_text(note)
        return self.database.add_application(
            clean_company, clean_role, parsed_date, clean_stage, clean_note
        )

    def list_applications(self) -> list[Application]:
        """Return all company applications."""
        return self.database.list_applications()

    def update_application_stage(
        self, application_id: int, stage: ApplicationStage | str
    ) -> Application:
        """Validate and update an application's current stage."""
        valid_id = self._positive_id(application_id, "Application ID")
        clean_stage = self._enum_value(stage, ApplicationStage, "application stage")
        if not self.database.update_application_stage(valid_id, clean_stage):
            raise NotFoundError(f"Application ID {valid_id} was not found.")
        for application in self.database.list_applications():
            if application.id == valid_id:
                return application
        raise NotFoundError(f"Application ID {valid_id} was not found.")

    def set_weekly_goal(
        self, week_start: str | date, target_hours: float
    ) -> WeeklyGoal:
        """Set a non-negative study goal for a Monday-starting week."""
        parsed_start = parse_iso_date(week_start, "Week start")
        if parsed_start.weekday() != 0:
            raise ValidationError("Week start must be a Monday.")
        valid_hours = self._finite_number(target_hours, "Weekly goal")
        if valid_hours < 0:
            raise ValidationError("Weekly goal cannot be negative.")
        return self.database.set_weekly_goal(parsed_start, valid_hours)

    def get_dashboard(self, today: date | None = None) -> Dashboard:
        """Calculate progress for the week containing today."""
        current_date = today or date.today()
        week_start = current_date - timedelta(days=current_date.weekday())
        week_end = week_start + timedelta(days=6)
        topics = self.database.list_topics()
        completed_count = sum(
            topic.status is TopicStatus.COMPLETED for topic in topics
        )
        completion = (
            round(completed_count / len(topics) * 100, 1) if topics else 0.0
        )
        logs = self.database.list_study_logs(week_start, week_end)
        weekly_hours = round(sum(log.hours for log in logs), 2)
        mock_tests = self.database.list_mock_tests()
        average_score = (
            round(sum(test.score for test in mock_tests) / len(mock_tests), 1)
            if mock_tests
            else 0.0
        )
        applications = self.database.list_applications()
        pipeline = {
            stage: sum(application.stage is stage for application in applications)
            for stage in ApplicationStage
        }
        goal = self.database.get_weekly_goal(week_start)
        return Dashboard(
            week_start=week_start,
            week_end=week_end,
            completed_topics=completed_count,
            total_topics=len(topics),
            completion_percentage=completion,
            weekly_hours=weekly_hours,
            weekly_goal=goal.target_hours if goal is not None else None,
            average_mock_score=average_score,
            application_pipeline=pipeline,
        )

    def export_report(self, destination: str | Path) -> Path:
        """Export topics, study logs, tests, applications, and goals as CSV."""
        rows: list[dict[str, object]] = []
        for topic in self.database.list_topics():
            rows.append(
                {
                    "record_type": "topic",
                    "id": topic.id,
                    "name": topic.name,
                    "category": topic.category.value,
                    "status": topic.status.value,
                }
            )
        for log in self.database.list_study_logs():
            rows.append(
                {
                    "record_type": "study_log",
                    "id": log.id,
                    "date": log.study_date.isoformat(),
                    "category": log.category.value if log.category else "",
                    "hours": log.hours,
                    "note": log.note or "",
                }
            )
        for test in self.database.list_mock_tests():
            rows.append(
                {
                    "record_type": "mock_test",
                    "id": test.id,
                    "date": test.test_date.isoformat(),
                    "name": test.name,
                    "score": test.score,
                }
            )
        for application in self.database.list_applications():
            rows.append(
                {
                    "record_type": "application",
                    "id": application.id,
                    "date": application.applied_date.isoformat(),
                    "company": application.company,
                    "role": application.role,
                    "stage": application.stage.value,
                    "note": application.note or "",
                }
            )
        for goal in self.database.list_weekly_goals():
            rows.append(
                {
                    "record_type": "weekly_goal",
                    "id": goal.id,
                    "week_start": goal.week_start.isoformat(),
                    "target_hours": goal.target_hours,
                }
            )
        return write_csv_report(destination, rows)

    @staticmethod
    def _required_text(value: str, field_name: str) -> str:
        """Return trimmed non-empty text or raise a validation error."""
        if not isinstance(value, str) or not value.strip():
            raise ValidationError(f"{field_name} cannot be blank.")
        return value.strip()

    @staticmethod
    def _optional_text(value: str | None) -> str | None:
        """Normalize optional text, mapping blank values to None."""
        if value is None:
            return None
        if not isinstance(value, str):
            raise ValidationError("Optional note must be text.")
        clean_value = value.strip()
        return clean_value or None

    @staticmethod
    def _finite_number(value: float, field_name: str) -> float:
        """Convert a numeric value and reject NaN or infinity."""
        if isinstance(value, bool):
            raise ValidationError(f"{field_name} must be a number.")
        try:
            number = float(value)
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValidationError(f"{field_name} must be a number.") from exc
        if not math.isfinite(number):
            raise ValidationError(f"{field_name} must be a finite number.")
        return number

    @staticmethod
    def _positive_id(value: int, field_name: str) -> int:
        """Validate and return a positive integer record ID."""
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
            raise ValidationError(f"{field_name} must be a positive integer.")
        return value

    @staticmethod
    def _enum_value(value: object, enum_type: type[EnumType], field_name: str) -> EnumType:
        """Return a supported enum member from its member or string value."""
        if isinstance(value, enum_type):
            return value
        if isinstance(value, str):
            try:
                return enum_type(value.strip())
            except ValueError as exc:
                supported = ", ".join(member.value for member in enum_type)
                raise ValidationError(
                    f"Invalid {field_name} '{value}'. Choose one of: {supported}."
                ) from exc
        supported = ", ".join(member.value for member in enum_type)
        raise ValidationError(
            f"Invalid {field_name}. Choose one of: {supported}."
        )
