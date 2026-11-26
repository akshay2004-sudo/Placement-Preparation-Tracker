# Placement Preparation Tracker

A local command-line tracker for placement-preparation topics, study hours, mock
tests, company applications, weekly goals, and progress reports. It uses Python
3.10+, the standard library, and SQLite; no package installation or database
server is needed.

## Setup

1. Open this folder in VS Code.
2. Open the integrated terminal at the project root.
3. Confirm Python 3.10 or newer is available:

   ```powershell
   python --version
   ```

The application stores its SQLite database locally in the project directory by
default. Do not commit the generated database file if it contains personal data.

## Run

The source package is under `src`. In a PowerShell terminal:

```powershell
$env:PYTHONPATH = "src"
python -m placement_tracker
```

The app will initialize its local database on first run and show the main menu.
The exact menu and options are provided by the implementation.

## Run tests

From the project root:

```powershell
python -m unittest discover -v
```

Tests use in-memory SQLite databases and temporary files. They do not alter the
application's persistent database.

## Sample session

Example PowerShell interaction using the implemented menu and prompt order:

```text
Placement Preparation Tracker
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
0. Exit
Choice: 11
Target hours: 10
Week start Monday (YYYY-MM-DD): 2026-11-23
Weekly goal set to 10.0 hours for 2026-11-23.

Choice: 5
Study hours: 2
Date (YYYY-MM-DD): 2026-11-23
Category (DSA, Aptitude, Core CS, HR, Projects) or blank: DSA
Note (optional): Practice session
Study hours logged for 2026-11-23.

Choice: 6
Date (YYYY-MM-DD): 2026-11-24
Test name: Mock 1
Score (0-100): 80
Recorded mock test #1: 80.0%.

Choice: 8
Company: Acme
Role: Engineer
Application date (YYYY-MM-DD): 2026-11-25
Stage (Applied, Test, Technical, HR, Offer, Rejected): Applied
Note (optional):
Added application #1: Acme.

Choice: 12
Progress dashboard
Topic completion: 0.0% (0/0)
Study hours this week (2026-11-23 to 2026-11-29): 2.0
Weekly goal: 10.0 hours
Average mock score: 80.0%
Application pipeline: Applied 1, Test 0, Technical 0, HR 0, Offer 0, Rejected 0

Choice: 13
CSV destination path: report.csv
CSV report exported to report.csv.

Choice: 0
Goodbye.
```

## Project documentation

- [Requirements specification](docs/SRS.md)
- [Architecture and data design](docs/DESIGN.md)
- [Test life cycle and traceability](docs/STLC.md)
- [Test cases](docs/TEST_CASES.md)

## Future enhancements

- Add configurable dashboard date ranges and historical weekly summaries.
- Add reminders and calendar export while keeping the core app offline-first.
- Add backup/restore and migration support for database schema changes.
- Add optional topic tags and per-company interview notes.
- Add richer report layouts while retaining CSV compatibility.
