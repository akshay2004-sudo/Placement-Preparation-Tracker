# Software Requirements Specification

## 1. Purpose and scope

Placement Preparation Tracker is a local, menu-driven command-line application for
organizing placement preparation. It stores data in SQLite and uses only the Python
standard library. It does not require network access, third-party packages, or a
separate database server.

## 2. Users and operating assumptions

- The primary user is a student preparing for placement interviews.
- The application runs in a VS Code terminal with Python 3.10 or newer.
- Data is stored in a local SQLite database file unless a database connection is
  explicitly supplied by a test.
- Dates use ISO format (`YYYY-MM-DD`); study durations and scores are numeric.

## 3. Functional requirements

| ID | Requirement |
|---|---|
| FR-01 | The application shall create, list, update, and remove preparation topics. |
| FR-02 | Each topic shall have a name, one category (DSA, Aptitude, Core CS, HR, Projects), and one status (Not Started, In Progress, Completed). |
| FR-03 | The application shall record study hours against a calendar date, with an optional category and note. |
| FR-04 | The application shall record mock tests with a date, name, and percentage score from 0 through 100. |
| FR-05 | The application shall record company applications with company, role, application date, and stage. |
| FR-06 | Application stages shall be Applied, Test, Technical, HR, Offer, or Rejected. |
| FR-07 | The application shall allow a weekly study-hours goal for a Monday-starting week. |
| FR-08 | The dashboard shall show topic completion percentage, study hours for the current Monday-through-Sunday week, average mock-test percentage, and application counts by stage. |
| FR-09 | The application shall export a human-readable report to CSV at a user-selected path. |
| FR-10 | The CLI shall validate user input, show actionable errors, and allow the user to return to the menu or exit. |
| FR-11 | Persistent data shall be stored using SQLite tables with constraints appropriate to the data. |

## 4. Non-functional requirements

| ID | Requirement |
|---|---|
| NFR-01 | The application shall run on Python 3.10+ using only the standard library. |
| NFR-02 | The code shall be organized into models, database, services, CLI, and utility modules. |
| NFR-03 | Public functions and classes shall use type hints and docstrings. |
| NFR-04 | Invalid values and database errors shall be handled explicitly; failures shall not be reported as successful operations. |
| NFR-05 | Tests shall use `unittest` and an in-memory SQLite database. |
| NFR-06 | The test suite shall run from the project root using `python -m unittest discover`. |
| NFR-07 | CSV output shall use the standard `csv` module and be readable by common spreadsheet applications. |
| NFR-08 | Stored data shall remain local; the application shall not send data over a network. |

## 5. User stories and acceptance criteria

### US-01: Organize preparation topics

As a student, I want to create and update topics by category and status so I can
see what I have prepared.

- Acceptance: valid topics can be added, listed, updated, and removed.
- Acceptance: unsupported categories, statuses, and blank names are rejected.

### US-02: Record daily effort

As a student, I want to log study hours by date so I can review my consistency.

- Acceptance: a valid date and positive number of hours are stored.
- Acceptance: weekly hours include only entries from the current Monday through Sunday.

### US-03: Review mock-test performance

As a student, I want to log mock-test scores and see my average so I can measure
progress.

- Acceptance: scores in the inclusive range 0–100 are accepted.
- Acceptance: the dashboard average is the arithmetic mean of recorded scores;
  no tests produce a displayed value of 0.

### US-04: Track applications

As a student, I want to record company applications and update interview stages so
I can manage my pipeline.

- Acceptance: each application has a company, role, date, and valid stage.
- Acceptance: the dashboard shows a count for every supported stage, including zero.

### US-05: Set a weekly goal

As a student, I want to set my weekly study-hours target so I can compare actual
effort with my goal.

- Acceptance: one non-negative goal can be set for a Monday-starting week.
- Acceptance: the dashboard reports the goal alongside hours logged for that week.

### US-06: Export progress

As a student, I want to export my tracker data to CSV so I can keep or review a
portable report.

- Acceptance: the chosen output path receives a CSV report with headers.
- Acceptance: an invalid or unwritable path reports an error without claiming export
  succeeded.

## 6. Out of scope

- Cloud synchronization, accounts, and multi-user access.
- Automated job-board integrations or email notifications.
- GUI or web interface.
- Predictive analytics or recommendations.
