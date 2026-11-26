"""Unit and integration tests for tracker service operations."""

import csv
import sqlite3
import tempfile
from datetime import date
from pathlib import Path

from placement_tracker.models import (
    ApplicationStage,
    ExportError,
    NotFoundError,
    StorageError,
    TopicCategory,
    TopicStatus,
    ValidationError,
)
from placement_tracker.utils import parse_iso_date
from tests.helpers import ServiceTestCase


class TopicServiceTests(ServiceTestCase):
    """Tests for preparation topic validation and persistence."""

    def test_tc_01_add_topic(self) -> None:
        topic = self.service.add_topic("Arrays", "DSA", "Not Started")
        self.assertEqual(topic.name, "Arrays")
        self.assertEqual(topic.category, TopicCategory.DSA)
        self.assertEqual(topic.status, TopicStatus.NOT_STARTED)

    def test_tc_02_trim_topic_name(self) -> None:
        topic = self.service.add_topic("  Arrays  ", "DSA")
        self.assertEqual(topic.name, "Arrays")

    def test_tc_03_reject_blank_topic_name(self) -> None:
        with self.assertRaises(ValidationError):
            self.service.add_topic("  ", "DSA")
        self.assertEqual(self.service.list_topics(), [])

    def test_tc_04_reject_invalid_topic_category(self) -> None:
        with self.assertRaises(ValidationError):
            self.service.add_topic("Arrays", "Science")

    def test_tc_05_reject_invalid_topic_status(self) -> None:
        with self.assertRaises(ValidationError):
            self.service.add_topic("Arrays", "DSA", "Done")

    def test_tc_06_update_topic_status(self) -> None:
        topic = self.service.add_topic("Arrays", "DSA")
        updated = self.service.update_topic(topic.id, status="Completed")
        self.assertEqual(updated.status, TopicStatus.COMPLETED)
        self.assertEqual(self.service.list_topics()[0].status, TopicStatus.COMPLETED)

    def test_tc_07_reject_duplicate_topic_in_same_category(self) -> None:
        self.service.add_topic("Arrays", "DSA")
        with self.assertRaises(StorageError):
            self.service.add_topic("Arrays", "DSA")
        self.assertEqual(len(self.service.list_topics()), 1)

    def test_delete_topic(self) -> None:
        topic = self.service.add_topic("Arrays", "DSA")
        self.service.delete_topic(topic.id)
        self.assertEqual(self.service.list_topics(), [])

    def test_missing_topic_update_is_reported(self) -> None:
        with self.assertRaises(NotFoundError):
            self.service.update_topic(1, status="Completed")


class StudyLogTests(ServiceTestCase):
    """Tests for study-hour validation and date-bounded persistence."""

    def test_tc_08_accept_positive_study_duration(self) -> None:
        log = self.service.log_study_hours("2026-11-23", 1.5, "DSA")
        self.assertEqual(log.hours, 1.5)
        self.assertEqual(log.study_date, date(2026, 11, 23))

    def test_tc_09_reject_zero_study_duration(self) -> None:
        with self.assertRaises(ValidationError):
            self.service.log_study_hours("2026-11-23", 0)

    def test_tc_10_reject_negative_study_duration(self) -> None:
        with self.assertRaises(ValidationError):
            self.service.log_study_hours("2026-11-23", -0.5)

    def test_tc_11_reject_malformed_study_date(self) -> None:
        with self.assertRaises(ValidationError):
            self.service.log_study_hours("2026-2-3", 1)

    def test_tc_12_persist_study_log(self) -> None:
        log = self.service.log_study_hours("2026-11-23", 2, "Core CS", "Trees")
        persisted = self.service.list_study_logs()
        self.assertEqual(len(persisted), 1)
        self.assertEqual(persisted[0], log)

    def test_15_reject_non_finite_study_hours(self) -> None:
        with self.assertRaises(ValidationError):
            self.service.log_study_hours("2026-11-23", float("inf"))

    def test_16_reject_reversed_study_log_range(self) -> None:
        with self.assertRaises(ValidationError):
            self.service.list_study_logs("2026-11-24", "2026-11-23")


class MockTestServiceTests(ServiceTestCase):
    """Tests for mock-test score handling."""

    def test_tc_13_accept_score_lower_boundary(self) -> None:
        test = self.service.add_mock_test("2026-11-23", "Practice", 0)
        self.assertEqual(test.score, 0)

    def test_tc_14_accept_score_upper_boundary(self) -> None:
        test = self.service.add_mock_test("2026-11-23", "Practice", 100)
        self.assertEqual(test.score, 100)

    def test_tc_15_reject_score_below_range(self) -> None:
        with self.assertRaises(ValidationError):
            self.service.add_mock_test("2026-11-23", "Practice", -0.01)

    def test_tc_16_reject_score_above_range(self) -> None:
        with self.assertRaises(ValidationError):
            self.service.add_mock_test("2026-11-23", "Practice", 100.01)

    def test_reject_blank_mock_test_name(self) -> None:
        with self.assertRaises(ValidationError):
            self.service.add_mock_test("2026-11-23", " ", 50)


class ApplicationServiceTests(ServiceTestCase):
    """Tests for company application creation and stage updates."""

    def test_tc_17_create_application(self) -> None:
        application = self.service.add_application(
            "Acme", "Engineer", "2026-11-23", "Applied"
        )
        self.assertEqual(application.company, "Acme")
        self.assertEqual(application.role, "Engineer")
        self.assertEqual(application.stage, ApplicationStage.APPLIED)

    def test_tc_18_reject_blank_company(self) -> None:
        with self.assertRaises(ValidationError):
            self.service.add_application(" ", "Engineer", "2026-11-23")

    def test_tc_19_reject_blank_role(self) -> None:
        with self.assertRaises(ValidationError):
            self.service.add_application("Acme", " ", "2026-11-23")

    def test_tc_20_accept_all_application_stages(self) -> None:
        for stage in ApplicationStage:
            with self.subTest(stage=stage):
                application = self.service.add_application(
                    f"Company {stage.value}",
                    "Engineer",
                    "2026-11-23",
                    stage,
                )
                self.assertEqual(application.stage, stage)

    def test_tc_21_reject_unknown_application_stage(self) -> None:
        with self.assertRaises(ValidationError):
            self.service.add_application(
                "Acme", "Engineer", "2026-11-23", "Screening"
            )

    def test_update_application_stage(self) -> None:
        application = self.service.add_application("Acme", "Engineer", "2026-11-23")
        updated = self.service.update_application_stage(application.id, "Technical")
        self.assertEqual(updated.stage, ApplicationStage.TECHNICAL)


class WeeklyGoalTests(ServiceTestCase):
    """Tests for weekly-hours target validation and upsert behavior."""

    def test_tc_22_accept_zero_weekly_goal(self) -> None:
        goal = self.service.set_weekly_goal("2026-11-23", 0)
        self.assertEqual(goal.target_hours, 0)

    def test_tc_23_reject_negative_weekly_goal(self) -> None:
        with self.assertRaises(ValidationError):
            self.service.set_weekly_goal("2026-11-23", -1)

    def test_reject_non_monday_week_start(self) -> None:
        with self.assertRaises(ValidationError):
            self.service.set_weekly_goal("2026-11-24", 10)

    def test_tc_24_weekly_goal_upserts_same_week(self) -> None:
        self.service.set_weekly_goal("2026-11-23", 5)
        updated = self.service.set_weekly_goal("2026-11-23", 8)
        goals = self.database.list_weekly_goals()
        self.assertEqual(updated.target_hours, 8)
        self.assertEqual(len(goals), 1)


class DashboardTests(ServiceTestCase):
    """Tests for progress dashboard calculations and boundaries."""

    def test_tc_25_empty_topic_completion_is_zero(self) -> None:
        dashboard = self.service.get_dashboard(date(2026, 11, 26))
        self.assertEqual(dashboard.completion_percentage, 0)

    def test_tc_26_calculate_topic_completion(self) -> None:
        self.service.add_topic("A", "DSA", "Completed")
        self.service.add_topic("B", "DSA", "In Progress")
        self.service.add_topic("C", "DSA")
        self.service.add_topic("D", "DSA")
        dashboard = self.service.get_dashboard(date(2026, 11, 26))
        self.assertEqual(dashboard.completion_percentage, 25.0)

    def test_tc_27_sum_current_week_hours_inclusive_of_monday_and_sunday(self) -> None:
        self.service.log_study_hours("2026-11-22", 100)
        self.service.log_study_hours("2026-11-23", 1)
        self.service.log_study_hours("2026-11-29", 2)
        self.service.log_study_hours("2026-11-30", 200)
        dashboard = self.service.get_dashboard(date(2026, 11, 26))
        self.assertEqual(dashboard.week_start, date(2026, 11, 23))
        self.assertEqual(dashboard.week_end, date(2026, 11, 29))
        self.assertEqual(dashboard.weekly_hours, 3)

    def test_tc_28_empty_mock_average_is_zero(self) -> None:
        dashboard = self.service.get_dashboard(date(2026, 11, 26))
        self.assertEqual(dashboard.average_mock_score, 0)

    def test_tc_29_calculate_average_mock_score(self) -> None:
        self.service.add_mock_test("2026-11-23", "A", 80)
        self.service.add_mock_test("2026-11-24", "B", 90)
        dashboard = self.service.get_dashboard(date(2026, 11, 26))
        self.assertEqual(dashboard.average_mock_score, 85.0)

    def test_tc_40_pipeline_includes_all_stages_and_zero_counts(self) -> None:
        self.service.add_application("Acme", "Engineer", "2026-11-23", "Applied")
        dashboard = self.service.get_dashboard(date(2026, 11, 26))
        self.assertEqual(dashboard.application_pipeline[ApplicationStage.APPLIED], 1)
        self.assertEqual(len(dashboard.application_pipeline), len(ApplicationStage))
        self.assertEqual(dashboard.application_pipeline[ApplicationStage.OFFER], 0)


class CsvExportTests(ServiceTestCase):
    """Tests for exported report contents and expected I/O failures."""

    def test_tc_30_export_contains_all_record_types(self) -> None:
        self.service.add_topic("Arrays", "DSA")
        self.service.log_study_hours("2026-11-23", 2)
        self.service.add_mock_test("2026-11-23", "Practice", 80)
        self.service.add_application("Acme", "Engineer", "2026-11-23")
        self.service.set_weekly_goal("2026-11-23", 10)
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self.service.export_report(Path(temp_dir) / "report.csv")
            with path.open(encoding="utf-8", newline="") as csv_file:
                rows = list(csv.DictReader(csv_file))
        self.assertEqual(
            {row["record_type"] for row in rows},
            {"topic", "study_log", "mock_test", "application", "weekly_goal"},
        )

    def test_tc_31_csv_round_trip_quotes_special_characters(self) -> None:
        company = 'Acme, "Research"'
        self.service.add_application(company, "Engineer", "2026-11-23")
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self.service.export_report(Path(temp_dir) / "report.csv")
            with path.open(encoding="utf-8", newline="") as csv_file:
                rows = list(csv.DictReader(csv_file))
        self.assertEqual(rows[0]["company"], company)

    def test_tc_32_invalid_csv_destination_raises_export_error(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            with self.assertRaises(ExportError):
                self.service.export_report(Path(temp_dir))


class UtilityTests(ServiceTestCase):
    """Tests for utility validation and parameterized persistence."""

    def test_parse_iso_date_rejects_noncanonical_date(self) -> None:
        with self.assertRaises(ValidationError):
            parse_iso_date("2026-2-3")

    def test_tc_38_parameterized_topic_name_is_stored_literally(self) -> None:
        name = "Arrays'; DROP TABLE topics; --"
        topic = self.service.add_topic(name, "DSA")
        self.assertEqual(topic.name, name)
        self.assertEqual(len(self.service.list_topics()), 1)

    def test_nan_score_is_rejected(self) -> None:
        with self.assertRaises(ValidationError):
            self.service.add_mock_test("2026-11-23", "Practice", float("nan"))

    def test_bool_is_not_accepted_as_numeric_duration(self) -> None:
        with self.assertRaises(ValidationError):
            self.service.log_study_hours("2026-11-23", True)


class DatabaseConstraintTests(ServiceTestCase):
    """Tests for SQLite schema initialization, isolation, and constraints."""

    def test_tc_35_schema_initialization_is_idempotent(self) -> None:
        self.database.initialize()
        self.database.initialize()
        self.service.add_topic("Arrays", "DSA")
        self.assertEqual(len(self.service.list_topics()), 1)

    def test_tc_36_invalid_category_is_rejected_by_sqlite(self) -> None:
        with self.assertRaises(sqlite3.IntegrityError):
            self.connection.execute(
                "INSERT INTO topics (name, category, status) VALUES (?, ?, ?)",
                ("Topic", "Science", "Not Started"),
            )

    def test_tc_37_out_of_range_score_is_rejected_by_sqlite(self) -> None:
        with self.assertRaises(sqlite3.IntegrityError):
            self.connection.execute(
                "INSERT INTO mock_tests (test_date, name, score) VALUES (?, ?, ?)",
                ("2026-11-23", "Practice", 101),
            )

    def test_tc_39_independent_memory_connections_are_isolated(self) -> None:
        self.service.add_topic("Arrays", "DSA")
        second_connection = sqlite3.connect(":memory:")
        try:
            second_connection.executescript(
                "CREATE TABLE topics (id INTEGER PRIMARY KEY, name TEXT);"
            )
            self.assertEqual(
                second_connection.execute("SELECT COUNT(*) FROM topics").fetchone()[0],
                0,
            )
        finally:
            second_connection.close()
