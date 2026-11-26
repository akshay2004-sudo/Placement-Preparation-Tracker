# Software Testing Life Cycle

## 1. Requirement analysis and traceability

The verification baseline is the functional and non-functional requirements in
[`SRS.md`](./SRS.md). Every functional requirement is covered by one or more test
cases in [`TEST_CASES.md`](./TEST_CASES.md).

| Requirement | Verification evidence |
|---|---|
| FR-01, FR-02 | TC-01–TC-07 |
| FR-03 | TC-08–TC-12 |
| FR-04 | TC-13–TC-16 |
| FR-05, FR-06 | TC-17–TC-21 |
| FR-07 | TC-22–TC-24 |
| FR-08 | TC-25–TC-29 |
| FR-09 | TC-30–TC-32 |
| FR-10 | TC-33–TC-34 |
| FR-11 | TC-35–TC-37 |
| NFR-01–NFR-08 | TC-35–TC-40 and test execution review |

## 2. Test plan

### Scope

Verify domain validation, SQLite schema and persistence, service calculations,
CSV export, and CLI interaction. Test only local behavior; no external services
or databases exist in scope.

### Strategy

- **Unit:** test pure validation/formatting and service rules using an in-memory
  SQLite connection.
- **Integration:** exercise services against initialized in-memory SQLite and
  verify persisted records, dashboard calculations, and exported CSV contents.
- **CLI:** test representative menu actions and invalid-input handling with
  redirected standard input/output where practical.
- **Regression:** run all tests with `python -m unittest discover -v`.
- **Manual acceptance:** launch the CLI in the VS Code terminal and follow the
  sample workflow in the root README.

### Entry criteria

- Requirements and domain values are agreed and documented.
- Implementation modules are importable on Python 3.10+.
- Tests use only the standard library and create an isolated database per test.

### Exit criteria

- All required test cases have a recorded result.
- No open critical or high severity defects remain.
- Full `unittest` discovery passes.
- Dashboard calculations, constraints, and CSV headers/content meet their
  documented requirements.

### Risks and mitigations

| Risk | Mitigation |
|---|---|
| Date/week boundary errors | Freeze the clock or pass explicit dates in unit tests; cover Monday and Sunday. |
| Floating-point rounding differences | Assert documented rounded values and test calculation inputs directly. |
| SQLite connections leak between tests | Create and close a fresh `:memory:` connection for every test case. |
| Invalid input is silently accepted | Test both service validation and database constraints. |
| CSV path or newline behavior differs by OS | Use temporary directories and `csv` module; open with `newline=""`. |
| Interactive CLI tests become brittle | Keep business rules in services and test CLI only for key prompts/error behavior. |

## 3. Test environment

- Python 3.10 or newer.
- VS Code integrated terminal on Windows.
- Python standard library only.
- `sqlite3.connect(":memory:")` for test databases.
- `tempfile` temporary directories for CSV output tests.
- No network, package installation, or external database required.

## 4. Test execution

Run from the project root:

```powershell
python -m unittest discover -v
```

| Suite / cases | Passed | Failed | Skipped | Result |
|---|---:|---:|---:|---|
| Traceable planned cases (TC-01–TC-40) | 40 | 0 | 0 | Passed |
| Supplemental validation and CLI tests | 12 | 0 | 0 | Passed |
| **Total unittest cases** | **52** | **0** | **0** | **Passed** |

## 5. Defect log and closure

### Bug log

| Defect ID | Description | Severity | Status |
|---|---|---|---|
| — | No defects observed in the executed test suite. | — | — |

### Defect summary

52 tests executed; 52 passed, 0 failed, and 0 skipped. No defects were observed.

### Test summary report

| Item | Status |
|---|---|
| Planned cases | 40 (see `TEST_CASES.md`) |
| Executed cases | 52, including 12 supplemental cases |
| Pass / fail / skipped | 52 / 0 / 0 |
| Open defects | 0 observed |
| Closure decision | Passed; exit criteria met for the implemented scope |

Testing is closed only when the exit criteria above are met and the execution
tables are updated with actual results.
