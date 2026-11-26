"""Menu-driven command-line interface."""

from __future__ import annotations

import sqlite3
from collections.abc import Callable
from pathlib import Path

from .database import Database
from .models import (
    ApplicationStage,
    TopicCategory,
    TopicStatus,
    TrackerError,
    ValidationError,
)
from .services import TrackerService
from .utils import format_dashboard

InputFunction = Callable[[str], str]
OutputFunction = Callable[[str], None]


MENU = """\
1. Add topic
2. List topics
3. Update topic
4. Delete topic
5. Log study hours
6. Record mock test
7. List mock tests
8. Add company application
9. List applications
10. Update application stage
11. Set weekly goal
12. View dashboard
13. Export CSV report
0. Exit"""


def run_cli(
    service: TrackerService,
    input_fn: InputFunction = input,
    output_fn: OutputFunction = print,
) -> None:
    """Run the interactive menu until the user exits."""
    output_fn("Placement Preparation Tracker")
    while True:
        output_fn(MENU)
        try:
            choice = input_fn("Choice: ").strip()
        except EOFError:
            output_fn("Goodbye.")
            return
        if choice == "0":
            output_fn("Goodbye.")
            return
        try:
            _handle_choice(choice, service, input_fn, output_fn)
        except TrackerError as exc:
            output_fn(f"Error: {exc}")


def _handle_choice(
    choice: str,
    service: TrackerService,
    input_fn: InputFunction,
    output_fn: OutputFunction,
) -> None:
    """Execute one menu action."""
    actions = {
        "1": _add_topic,
        "2": _list_topics,
        "3": _update_topic,
        "4": _delete_topic,
        "5": _log_study_hours,
        "6": _record_mock_test,
        "7": _list_mock_tests,
        "8": _add_application,
        "9": _list_applications,
        "10": _update_application_stage,
        "11": _set_weekly_goal,
        "12": _show_dashboard,
        "13": _export_report,
    }
    action = actions.get(choice)
    if action is None:
        output_fn("Invalid menu choice. Select a listed option.")
        return
    action(service, input_fn, output_fn)


def _add_topic(
    service: TrackerService, input_fn: InputFunction, output_fn: OutputFunction
) -> None:
    topic = service.add_topic(
        input_fn("Topic name: "),
        input_fn(f"Category ({_choices(TopicCategory)}): "),
        input_fn(f"Status ({_choices(TopicStatus)}): ") or TopicStatus.NOT_STARTED.value,
    )
    output_fn(f"Added topic #{topic.id}: {topic.name} [{topic.category.value}]")


def _list_topics(
    service: TrackerService, input_fn: InputFunction, output_fn: OutputFunction
) -> None:
    del input_fn
    topics = service.list_topics()
    if not topics:
        output_fn("No topics found.")
        return
    for topic in topics:
        output_fn(
            f"#{topic.id} {topic.name} | {topic.category.value} | "
            f"{topic.status.value}"
        )


def _update_topic(
    service: TrackerService, input_fn: InputFunction, output_fn: OutputFunction
) -> None:
    topic_id = _read_int(input_fn, "Topic ID: ")
    status = input_fn(f"New status ({_choices(TopicStatus)}): ")
    topic = service.update_topic(topic_id, status=status)
    output_fn(f"Updated topic #{topic.id}: {topic.status.value}")


def _delete_topic(
    service: TrackerService, input_fn: InputFunction, output_fn: OutputFunction
) -> None:
    topic_id = _read_int(input_fn, "Topic ID: ")
    service.delete_topic(topic_id)
    output_fn(f"Deleted topic #{topic_id}.")


def _log_study_hours(
    service: TrackerService, input_fn: InputFunction, output_fn: OutputFunction
) -> None:
    hours = _read_float(input_fn, "Study hours: ")
    log = service.log_study_hours(
        input_fn("Date (YYYY-MM-DD): "),
        hours,
        input_fn(f"Category ({_choices(TopicCategory)}) or blank: ") or None,
        input_fn("Note (optional): ") or None,
    )
    output_fn(f"Study hours logged for {log.study_date.isoformat()}.")


def _record_mock_test(
    service: TrackerService, input_fn: InputFunction, output_fn: OutputFunction
) -> None:
    test_date = input_fn("Date (YYYY-MM-DD): ")
    name = input_fn("Test name: ")
    score = _read_float(input_fn, "Score (0-100): ")
    test = service.add_mock_test(
        test_date, name, score
    )
    output_fn(f"Recorded mock test #{test.id}: {test.score:.1f}%.")


def _list_mock_tests(
    service: TrackerService, input_fn: InputFunction, output_fn: OutputFunction
) -> None:
    del input_fn
    tests = service.list_mock_tests()
    if not tests:
        output_fn("No mock tests found.")
        return
    for test in tests:
        output_fn(
            f"#{test.id} {test.test_date.isoformat()} | {test.name} | "
            f"{test.score:.1f}%"
        )


def _add_application(
    service: TrackerService, input_fn: InputFunction, output_fn: OutputFunction
) -> None:
    application = service.add_application(
        input_fn("Company: "),
        input_fn("Role: "),
        input_fn("Application date (YYYY-MM-DD): "),
        input_fn(f"Stage ({_choices(ApplicationStage)}): ")
        or ApplicationStage.APPLIED.value,
        input_fn("Note (optional): ") or None,
    )
    output_fn(f"Added application #{application.id}: {application.company}.")


def _list_applications(
    service: TrackerService, input_fn: InputFunction, output_fn: OutputFunction
) -> None:
    del input_fn
    applications = service.list_applications()
    if not applications:
        output_fn("No applications found.")
        return
    for application in applications:
        output_fn(
            f"#{application.id} {application.company} | {application.role} | "
            f"{application.applied_date.isoformat()} | {application.stage.value}"
        )


def _update_application_stage(
    service: TrackerService, input_fn: InputFunction, output_fn: OutputFunction
) -> None:
    application_id = _read_int(input_fn, "Application ID: ")
    stage = input_fn(f"New stage ({_choices(ApplicationStage)}): ")
    application = service.update_application_stage(application_id, stage)
    output_fn(
        f"Updated application #{application.id}: {application.stage.value}."
    )


def _set_weekly_goal(
    service: TrackerService, input_fn: InputFunction, output_fn: OutputFunction
) -> None:
    hours = _read_float(input_fn, "Target hours: ")
    goal = service.set_weekly_goal(
        input_fn("Week start Monday (YYYY-MM-DD): "), hours
    )
    output_fn(
        f"Weekly goal set to {goal.target_hours:.1f} hours "
        f"for {goal.week_start.isoformat()}."
    )


def _show_dashboard(
    service: TrackerService, input_fn: InputFunction, output_fn: OutputFunction
) -> None:
    del input_fn
    output_fn(format_dashboard(service.get_dashboard()))


def _export_report(
    service: TrackerService, input_fn: InputFunction, output_fn: OutputFunction
) -> None:
    destination = input_fn("CSV destination path: ").strip()
    if not destination:
        raise ValidationError("CSV destination path cannot be blank.")
    exported_path = service.export_report(Path(destination))
    output_fn(f"CSV report exported to {exported_path}.")


def _read_int(input_fn: InputFunction, prompt: str) -> int:
    """Read an integer value or raise a user-facing validation error."""
    try:
        return int(input_fn(prompt).strip())
    except ValueError as exc:
        raise ValidationError("Enter a whole number.") from exc


def _read_float(input_fn: InputFunction, prompt: str) -> float:
    """Read a floating-point value or raise a user-facing validation error."""
    try:
        return float(input_fn(prompt).strip())
    except ValueError as exc:
        raise ValidationError("Enter a numeric value.") from exc


def _choices(enum_type: type[TopicCategory] | type[TopicStatus] | type[ApplicationStage]) -> str:
    """Return displayable comma-separated enum values."""
    return ", ".join(member.value for member in enum_type)


def main(database_path: str | Path = "placement_tracker.db") -> None:
    """Open the persistent database and start the interactive application."""
    database = Database.connect(database_path)
    try:
        run_cli(TrackerService(database))
    finally:
        database.close()


if __name__ == "__main__":
    main()
