"""SQLite schema initialization and persistence operations."""

from __future__ import annotations

import sqlite3
from datetime import date
from pathlib import Path
from typing import Any, Sequence

from .models import (
    Application,
    ApplicationStage,
    MockTest,
    StorageError,
    StudyLog,
    Topic,
    TopicCategory,
    TopicStatus,
    WeeklyGoal,
)

SCHEMA = """
CREATE TABLE IF NOT EXISTS topics (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    category TEXT NOT NULL CHECK (
        category IN ('DSA', 'Aptitude', 'Core CS', 'HR', 'Projects')
    ),
    status TEXT NOT NULL CHECK (
        status IN ('Not Started', 'In Progress', 'Completed')
    ),
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (name, category)
);

CREATE TABLE IF NOT EXISTS study_logs (
    id INTEGER PRIMARY KEY,
    study_date TEXT NOT NULL,
    hours REAL NOT NULL CHECK (hours > 0),
    category TEXT CHECK (
        category IS NULL OR
        category IN ('DSA', 'Aptitude', 'Core CS', 'HR', 'Projects')
    ),
    note TEXT
);

CREATE TABLE IF NOT EXISTS mock_tests (
    id INTEGER PRIMARY KEY,
    test_date TEXT NOT NULL,
    name TEXT NOT NULL,
    score REAL NOT NULL CHECK (score >= 0 AND score <= 100)
);

CREATE TABLE IF NOT EXISTS applications (
    id INTEGER PRIMARY KEY,
    company TEXT NOT NULL,
    role TEXT NOT NULL,
    applied_date TEXT NOT NULL,
    stage TEXT NOT NULL CHECK (
        stage IN ('Applied', 'Test', 'Technical', 'HR', 'Offer', 'Rejected')
    ),
    note TEXT
);

CREATE TABLE IF NOT EXISTS weekly_goals (
    id INTEGER PRIMARY KEY,
    week_start TEXT NOT NULL UNIQUE,
    target_hours REAL NOT NULL CHECK (target_hours >= 0)
);
"""


class Database:
    """Persistence gateway around a caller-supplied SQLite connection."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        """Create a database gateway for an open SQLite connection."""
        self.connection = connection
        self.connection.row_factory = sqlite3.Row

    @classmethod
    def connect(cls, database_path: str | Path = "placement_tracker.db") -> Database:
        """Open a database file and initialize its schema."""
        try:
            connection = sqlite3.connect(str(database_path))
            connection.execute("PRAGMA foreign_keys = ON")
        except sqlite3.Error as exc:
            raise StorageError(f"Unable to open database: {exc}") from exc
        database = cls(connection)
        try:
            database.initialize()
        except StorageError:
            connection.close()
            raise
        return database

    def initialize(self) -> None:
        """Create application tables if they do not already exist."""
        try:
            self.connection.executescript(SCHEMA)
            self.connection.commit()
        except sqlite3.Error as exc:
            self.connection.rollback()
            raise StorageError(f"Unable to initialize database: {exc}") from exc

    def close(self) -> None:
        """Close the underlying SQLite connection."""
        try:
            self.connection.close()
        except sqlite3.Error as exc:
            raise StorageError(f"Unable to close database: {exc}") from exc

    def add_topic(
        self, name: str, category: TopicCategory, status: TopicStatus
    ) -> Topic:
        """Insert a topic and return the persisted record."""
        topic_id = self._insert(
            "INSERT INTO topics (name, category, status) VALUES (?, ?, ?)",
            (name, category.value, status.value),
        )
        topic = self.get_topic(topic_id)
        if topic is None:
            raise StorageError("Topic was inserted but could not be retrieved.")
        return topic

    def get_topic(self, topic_id: int) -> Topic | None:
        """Return one topic by ID, or None when it does not exist."""
        row = self._fetch_one("SELECT * FROM topics WHERE id = ?", (topic_id,))
        return self._topic_from_row(row) if row is not None else None

    def list_topics(self) -> list[Topic]:
        """Return all topics ordered by category and name."""
        rows = self._fetch_all(
            "SELECT * FROM topics ORDER BY category, name, id", ()
        )
        return [self._topic_from_row(row) for row in rows]

    def update_topic(
        self,
        topic_id: int,
        name: str,
        category: TopicCategory,
        status: TopicStatus,
    ) -> bool:
        """Update topic fields; return whether a row was changed."""
        return self._update(
            """
            UPDATE topics
            SET name = ?, category = ?, status = ?, updated_at = datetime('now')
            WHERE id = ?
            """,
            (name, category.value, status.value, topic_id),
        )

    def delete_topic(self, topic_id: int) -> bool:
        """Delete a topic by ID and report whether it existed."""
        return self._update("DELETE FROM topics WHERE id = ?", (topic_id,))

    def add_study_log(
        self,
        study_date: date,
        hours: float,
        category: TopicCategory | None,
        note: str | None,
    ) -> StudyLog:
        """Insert a study log and return the persisted record."""
        log_id = self._insert(
            """
            INSERT INTO study_logs (study_date, hours, category, note)
            VALUES (?, ?, ?, ?)
            """,
            (
                study_date.isoformat(),
                hours,
                category.value if category is not None else None,
                note,
            ),
        )
        row = self._fetch_one("SELECT * FROM study_logs WHERE id = ?", (log_id,))
        if row is None:
            raise StorageError("Study log was inserted but could not be retrieved.")
        return self._study_log_from_row(row)

    def list_study_logs(
        self, start_date: date | None = None, end_date: date | None = None
    ) -> list[StudyLog]:
        """Return study logs, optionally bounded by inclusive dates."""
        clauses: list[str] = []
        parameters: list[str] = []
        if start_date is not None:
            clauses.append("study_date >= ?")
            parameters.append(start_date.isoformat())
        if end_date is not None:
            clauses.append("study_date <= ?")
            parameters.append(end_date.isoformat())
        where_clause = f" WHERE {' AND '.join(clauses)}" if clauses else ""
        rows = self._fetch_all(
            f"SELECT * FROM study_logs{where_clause} ORDER BY study_date, id",
            tuple(parameters),
        )
        return [self._study_log_from_row(row) for row in rows]

    def add_mock_test(self, test_date: date, name: str, score: float) -> MockTest:
        """Insert a mock-test result and return the persisted record."""
        test_id = self._insert(
            "INSERT INTO mock_tests (test_date, name, score) VALUES (?, ?, ?)",
            (test_date.isoformat(), name, score),
        )
        row = self._fetch_one("SELECT * FROM mock_tests WHERE id = ?", (test_id,))
        if row is None:
            raise StorageError("Mock test was inserted but could not be retrieved.")
        return self._mock_test_from_row(row)

    def list_mock_tests(self) -> list[MockTest]:
        """Return all mock-test results ordered by date."""
        rows = self._fetch_all(
            "SELECT * FROM mock_tests ORDER BY test_date, id", ()
        )
        return [self._mock_test_from_row(row) for row in rows]

    def add_application(
        self,
        company: str,
        role: str,
        applied_date: date,
        stage: ApplicationStage,
        note: str | None,
    ) -> Application:
        """Insert an application and return the persisted record."""
        application_id = self._insert(
            """
            INSERT INTO applications (company, role, applied_date, stage, note)
            VALUES (?, ?, ?, ?, ?)
            """,
            (company, role, applied_date.isoformat(), stage.value, note),
        )
        row = self._fetch_one(
            "SELECT * FROM applications WHERE id = ?", (application_id,)
        )
        if row is None:
            raise StorageError("Application was inserted but could not be retrieved.")
        return self._application_from_row(row)

    def list_applications(self) -> list[Application]:
        """Return all applications ordered by date and company."""
        rows = self._fetch_all(
            "SELECT * FROM applications ORDER BY applied_date, company, id", ()
        )
        return [self._application_from_row(row) for row in rows]

    def update_application_stage(
        self, application_id: int, stage: ApplicationStage
    ) -> bool:
        """Update an application's stage and report whether it existed."""
        return self._update(
            "UPDATE applications SET stage = ? WHERE id = ?",
            (stage.value, application_id),
        )

    def set_weekly_goal(self, week_start: date, target_hours: float) -> WeeklyGoal:
        """Insert or replace a goal for a week and return the saved goal."""
        self._execute_write(
            """
            INSERT INTO weekly_goals (week_start, target_hours)
            VALUES (?, ?)
            ON CONFLICT(week_start) DO UPDATE SET target_hours = excluded.target_hours
            """,
            (week_start.isoformat(), target_hours),
        )
        row = self._fetch_one(
            "SELECT * FROM weekly_goals WHERE week_start = ?",
            (week_start.isoformat(),),
        )
        if row is None:
            raise StorageError("Weekly goal was saved but could not be retrieved.")
        return self._weekly_goal_from_row(row)

    def get_weekly_goal(self, week_start: date) -> WeeklyGoal | None:
        """Return the goal for a week, or None when no goal is set."""
        row = self._fetch_one(
            "SELECT * FROM weekly_goals WHERE week_start = ?",
            (week_start.isoformat(),),
        )
        return self._weekly_goal_from_row(row) if row is not None else None

    def list_weekly_goals(self) -> list[WeeklyGoal]:
        """Return all weekly goals ordered by week start."""
        rows = self._fetch_all(
            "SELECT * FROM weekly_goals ORDER BY week_start", ()
        )
        return [self._weekly_goal_from_row(row) for row in rows]

    def _insert(self, statement: str, parameters: Sequence[Any]) -> int:
        """Execute and commit an insert, returning its row ID."""
        try:
            cursor = self.connection.execute(statement, parameters)
            self.connection.commit()
            return int(cursor.lastrowid)
        except sqlite3.Error as exc:
            self.connection.rollback()
            raise StorageError(f"Database write failed: {exc}") from exc

    def _update(self, statement: str, parameters: Sequence[Any]) -> bool:
        """Execute and commit an update or delete."""
        try:
            cursor = self.connection.execute(statement, parameters)
            self.connection.commit()
            return cursor.rowcount > 0
        except sqlite3.Error as exc:
            self.connection.rollback()
            raise StorageError(f"Database write failed: {exc}") from exc

    def _execute_write(self, statement: str, parameters: Sequence[Any]) -> None:
        """Execute and commit a write statement."""
        try:
            self.connection.execute(statement, parameters)
            self.connection.commit()
        except sqlite3.Error as exc:
            self.connection.rollback()
            raise StorageError(f"Database write failed: {exc}") from exc

    def _fetch_one(
        self, statement: str, parameters: Sequence[Any]
    ) -> sqlite3.Row | None:
        """Execute a query and return at most one row."""
        try:
            return self.connection.execute(statement, parameters).fetchone()
        except sqlite3.Error as exc:
            raise StorageError(f"Database read failed: {exc}") from exc

    def _fetch_all(
        self, statement: str, parameters: Sequence[Any]
    ) -> list[sqlite3.Row]:
        """Execute a query and return all rows."""
        try:
            return list(self.connection.execute(statement, parameters).fetchall())
        except sqlite3.Error as exc:
            raise StorageError(f"Database read failed: {exc}") from exc

    @staticmethod
    def _topic_from_row(row: sqlite3.Row) -> Topic:
        """Convert a topic row into its domain model."""
        return Topic(
            id=row["id"],
            name=row["name"],
            category=TopicCategory(row["category"]),
            status=TopicStatus(row["status"]),
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    @staticmethod
    def _study_log_from_row(row: sqlite3.Row) -> StudyLog:
        """Convert a study-log row into its domain model."""
        category = row["category"]
        return StudyLog(
            id=row["id"],
            study_date=date.fromisoformat(row["study_date"]),
            hours=float(row["hours"]),
            category=TopicCategory(category) if category is not None else None,
            note=row["note"],
        )

    @staticmethod
    def _mock_test_from_row(row: sqlite3.Row) -> MockTest:
        """Convert a mock-test row into its domain model."""
        return MockTest(
            id=row["id"],
            test_date=date.fromisoformat(row["test_date"]),
            name=row["name"],
            score=float(row["score"]),
        )

    @staticmethod
    def _application_from_row(row: sqlite3.Row) -> Application:
        """Convert an application row into its domain model."""
        return Application(
            id=row["id"],
            company=row["company"],
            role=row["role"],
            applied_date=date.fromisoformat(row["applied_date"]),
            stage=ApplicationStage(row["stage"]),
            note=row["note"],
        )

    @staticmethod
    def _weekly_goal_from_row(row: sqlite3.Row) -> WeeklyGoal:
        """Convert a weekly-goal row into its domain model."""
        return WeeklyGoal(
            id=row["id"],
            week_start=date.fromisoformat(row["week_start"]),
            target_hours=float(row["target_hours"]),
        )
