# Design

## 1. Architecture

The application uses a small layered design with no external dependencies.

```mermaid
flowchart TD
    User[Student] --> CLI[cli.py: menu and prompts]
    CLI --> Services[services.py: validation and use cases]
    Services --> Models[models.py: domain values and enums]
    Services --> Database[database.py: SQLite queries and transactions]
    Services --> Utils[utils.py: date, formatting, and CSV helpers]
    Database --> SQLite[(SQLite database)]
    Utils --> CSV[CSV report]
```

- **Models** define categories, statuses, application stages, and validated domain
  records.
- **Database** owns schema initialization and parameterized SQL operations. It
  accepts a SQLite connection so tests can supply `:memory:`.
- **Services** implement topic, study, mock-test, application, goal, dashboard,
  and export use cases.
- **CLI** handles prompts, menu navigation, and user-facing errors. It delegates
  business rules to services.
- **Utils** contains reusable date parsing, display formatting, and CSV helpers.

## 2. Data model

```mermaid
erDiagram
    TOPICS {
        INTEGER id PK
        TEXT name
        TEXT category
        TEXT status
        TEXT created_at
        TEXT updated_at
    }
    STUDY_LOGS {
        INTEGER id PK
        TEXT study_date
        REAL hours
        TEXT category
        TEXT note
    }
    MOCK_TESTS {
        INTEGER id PK
        TEXT test_date
        TEXT name
        REAL score
    }
    APPLICATIONS {
        INTEGER id PK
        TEXT company
        TEXT role
        TEXT applied_date
        TEXT stage
        TEXT note
    }
    WEEKLY_GOALS {
        INTEGER id PK
        TEXT week_start
        REAL target_hours
    }
```

## 3. SQLite schemas and invariants

Schema initialization creates the following tables if absent:

| Table | Columns and constraints |
|---|---|
| `topics` | `id INTEGER PRIMARY KEY`; `name TEXT NOT NULL`; `category TEXT NOT NULL` constrained to the five supported categories; `status TEXT NOT NULL` constrained to the three supported statuses; `created_at TEXT NOT NULL`; `updated_at TEXT NOT NULL`; unique `(name, category)` |
| `study_logs` | `id INTEGER PRIMARY KEY`; `study_date TEXT NOT NULL`; `hours REAL NOT NULL CHECK(hours > 0)`; nullable supported `category`; optional `note TEXT` |
| `mock_tests` | `id INTEGER PRIMARY KEY`; `test_date TEXT NOT NULL`; `name TEXT NOT NULL`; `score REAL NOT NULL CHECK(score >= 0 AND score <= 100)` |
| `applications` | `id INTEGER PRIMARY KEY`; `company TEXT NOT NULL`; `role TEXT NOT NULL`; `applied_date TEXT NOT NULL`; `stage TEXT NOT NULL` constrained to the six supported stages; optional `note TEXT` |
| `weekly_goals` | `id INTEGER PRIMARY KEY`; `week_start TEXT NOT NULL UNIQUE`; `target_hours REAL NOT NULL CHECK(target_hours >= 0)`; `week_start` is validated by the service as a Monday |

Dates are stored in ISO `YYYY-MM-DD` form. SQL statements use placeholders for
user-supplied values. Writes are committed only after successful validation and
execution.

## 4. Key flows

### Add or update a record

```mermaid
flowchart TD
    A[CLI collects values] --> B[Service parses and validates]
    B -->|invalid| C[Raise validation error]
    C --> D[CLI displays message and returns to menu]
    B -->|valid| E[Database executes parameterized statement]
    E -->|database error| F[Propagate explicit storage error]
    E -->|success| G[Commit and return result]
    G --> H[CLI confirms success]
```

### Dashboard

```mermaid
flowchart TD
    A[Dashboard menu action] --> B[Determine current Monday and Sunday]
    B --> C[Count completed and total topics]
    B --> D[Sum study hours in week]
    B --> E[Average mock-test percentage]
    B --> F[Count applications by each stage]
    C --> G[Build dashboard result]
    D --> G
    E --> G
    F --> G
    G --> H[Format and display]
```

### CSV export

```mermaid
flowchart TD
    A[CLI asks for destination] --> B[Service gathers report data]
    B --> C[Utils opens UTF-8 CSV with newline handling]
    C --> D[Write header and report rows]
    D -->|I/O error| E[Report explicit export failure]
    D -->|success| F[Confirm destination]
```

## 5. Dashboard definitions

- **Completion percentage** = completed topics / all topics × 100, rounded to one
  decimal place. With no topics, it is 0%.
- **Weekly hours** = sum of study-log hours whose date falls within the current
  Monday-through-Sunday week. The selected week's goal is included when set.
- **Average mock score** = arithmetic mean of all stored percentage scores,
  rounded to one decimal place. With no mock tests, it is 0%.
- **Application pipeline** = a count for each supported stage. Stages with no
  applications are shown with a count of 0.

## 6. Error handling

Services raise explicit validation errors for invalid input and storage errors for
SQLite failures. The CLI catches only expected application errors at its
user-interaction boundary, displays a useful message, and remains usable. CSV
write errors are reported and are never presented as successful exports.
