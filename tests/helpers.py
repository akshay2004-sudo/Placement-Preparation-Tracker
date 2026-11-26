"""Shared in-memory fixtures for tracker tests."""

import sqlite3
import unittest

from placement_tracker.database import Database
from placement_tracker.services import TrackerService


class ServiceTestCase(unittest.TestCase):
    """Provide an isolated in-memory database and tracker service."""

    def setUp(self) -> None:
        """Create a fresh SQLite database for the current test."""
        self.connection = sqlite3.connect(":memory:")
        self.database = Database(self.connection)
        self.database.initialize()
        self.service = TrackerService(self.database)

    def tearDown(self) -> None:
        """Close the per-test SQLite connection."""
        self.database.close()
