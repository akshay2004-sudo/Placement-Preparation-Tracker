"""Tests for menu navigation and CLI input handling."""

import sqlite3
import unittest

from placement_tracker.cli import run_cli
from placement_tracker.database import Database
from placement_tracker.services import TrackerService


class CliTests(unittest.TestCase):
    """Verify key command-line interactions using injected input and output."""

    def setUp(self) -> None:
        """Create an in-memory service and output collector."""
        self.connection = sqlite3.connect(":memory:")
        self.database = Database(self.connection)
        self.database.initialize()
        self.service = TrackerService(self.database)
        self.output: list[str] = []

    def tearDown(self) -> None:
        """Close the test database."""
        self.database.close()

    def test_tc_33_invalid_menu_selection_displays_error_and_continues(self) -> None:
        choices = iter(["not-a-choice", "0"])
        run_cli(self.service, lambda _prompt: next(choices), self.output.append)
        self.assertTrue(
            any("Invalid menu choice" in line for line in self.output)
        )
        self.assertEqual(self.output.count("Goodbye."), 1)

    def test_tc_34_exit_from_menu_terminates_cleanly(self) -> None:
        run_cli(self.service, lambda _prompt: "0", self.output.append)
        self.assertEqual(self.output[-1], "Goodbye.")

    def test_mock_test_menu_action_records_result(self) -> None:
        answers = iter(["6", "2026-11-25", "CLI mock", "75", "0"])
        run_cli(self.service, lambda _prompt: next(answers), self.output.append)
        tests = self.service.list_mock_tests()
        self.assertEqual(len(tests), 1)
        self.assertEqual(tests[0].name, "CLI mock")
        self.assertEqual(tests[0].score, 75)

    def test_invalid_number_is_reported_without_crashing(self) -> None:
        answers = iter(["5", "not-a-number", "0"])
        run_cli(self.service, lambda _prompt: next(answers), self.output.append)
        self.assertTrue(any("Enter a numeric value" in line for line in self.output))
