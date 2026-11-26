# Test Case Design

Tests are grouped by level. “Input” describes the fixture or action; IDs are
referenced by the traceability matrix in [`STLC.md`](./STLC.md). Database tests
use a fresh in-memory SQLite database. CSV tests use a temporary output path.

| ID | Level | Scenario | Input | Expected output |
|---|---|---|---|---|
| TC-01 | Unit | Create topic with valid values | `Arrays`, DSA, Not Started | Topic is accepted with supplied values. |
| TC-02 | Unit | Trim topic name | Name `"  Arrays  "` | Stored/displayed name is `Arrays`. |
| TC-03 | Unit | Reject blank topic name | Empty or whitespace-only name | Validation error; no topic is stored. |
| TC-04 | Unit | Reject unsupported topic category | Category `Science` | Validation error. |
| TC-05 | Unit | Reject unsupported topic status | Status `Done` | Validation error. |
| TC-06 | Integration | Update topic status | Existing DSA topic; set Completed | Topic is persisted with Completed status. |
| TC-07 | Integration | Reject duplicate topic in same category | Add same name/category twice | Duplicate is rejected; only one topic remains. |
| TC-08 | Unit | Accept positive study duration | 1.5 hours on valid date | Study entry is accepted. |
| TC-09 | Unit | Reject zero study duration | 0 hours | Validation error; no entry is stored. |
| TC-10 | Unit | Reject negative study duration | -0.5 hours | Validation error. |
| TC-11 | Unit | Reject malformed study date | `2026-2-3` | Date validation error. |
| TC-12 | Integration | Persist a study log | Valid date, 2 hours, DSA | Log can be read back with matching values. |
| TC-13 | Unit | Accept lower score boundary | Score 0 | Mock test is accepted. |
| TC-14 | Unit | Accept upper score boundary | Score 100 | Mock test is accepted. |
| TC-15 | Unit | Reject score below range | Score -0.01 | Validation error. |
| TC-16 | Unit | Reject score above range | Score 100.01 | Validation error. |
| TC-17 | Integration | Create a company application | Acme, Engineer, valid date, Applied | Application is stored with all fields. |
| TC-18 | Unit | Reject blank company | Whitespace company name | Validation error. |
| TC-19 | Unit | Reject blank role | Empty role | Validation error. |
| TC-20 | Unit | Accept every application stage | Each of six supported stages | Each stage is accepted. |
| TC-21 | Unit | Reject unknown application stage | Stage `Screening` | Validation error. |
| TC-22 | Unit | Accept zero weekly goal | Monday week start, 0 hours | Goal is accepted. |
| TC-23 | Unit | Reject negative weekly goal | Target -1 hour | Validation error. |
| TC-24 | Integration | Upsert weekly goal | Set then change same Monday's goal | One goal remains with the latest target. |
| TC-25 | Unit | Empty-topic completion boundary | No topics | Completion percentage is 0%. |
| TC-26 | Integration | Calculate mixed topic completion | 1 completed of 4 topics | Completion percentage is 25.0%. |
| TC-27 | Integration | Sum hours for current week | Entries Monday, Sunday, and prior Sunday | Only Monday and current Sunday hours are summed. |
| TC-28 | Unit | Empty mock-test average | No mock tests | Average score is 0%. |
| TC-29 | Integration | Average multiple scores | Scores 80 and 90 | Average mock score is 85.0%. |
| TC-30 | Integration | Export a CSV report | Valid data and temporary destination | File exists, has headers, and includes the supplied data. |
| TC-31 | Integration | CSV quotes special characters | Company name contains comma and quote | CSV round-trip preserves the original field value. |
| TC-32 | Integration | Report invalid export destination | Destination is an existing directory | Explicit I/O error; export is not reported as successful. |
| TC-33 | CLI | Invalid menu selection | Enter a non-menu value | Error message is shown and the menu remains available. |
| TC-34 | CLI | Exit from menu | Select exit option | CLI terminates cleanly. |
| TC-35 | Database | Initialize schema repeatedly | Call initialization twice | No error; tables remain usable. |
| TC-36 | Database | Enforce topic category constraint | Insert an invalid category directly | SQLite rejects the row. |
| TC-37 | Database | Enforce score constraint | Insert score 101 directly | SQLite rejects the row. |
| TC-38 | Database | Parameterized value containing SQL syntax | Store a topic name containing `'` | Value is stored literally; schema/data are unaffected. |
| TC-39 | Database | Isolate independent in-memory connections | Insert into connection A; query connection B | Connection B does not see connection A's row. |
| TC-40 | Integration | Application pipeline includes zero-count stages | One application at Applied | Dashboard includes all stages; only Applied has count 1. |

## Coverage notes

- **Positive:** TC-01, TC-06, TC-08, TC-12–TC-14, TC-17, TC-20, TC-22,
  TC-24, TC-26–TC-31, TC-35, TC-38, TC-40.
- **Negative:** TC-03–TC-05, TC-07, TC-09–TC-11, TC-15–TC-16, TC-18–TC-19,
  TC-21, TC-23, TC-32–TC-33, TC-36–TC-37.
- **Boundary:** TC-13–TC-14, TC-22, TC-25, TC-27–TC-28.
- **Database:** TC-06–TC-07, TC-12, TC-17, TC-24, TC-26–TC-27, TC-29,
  TC-35–TC-39.
- **Unit / integration / CLI:** The level column identifies the intended test
  layer; tests should remain deterministic and independent of a persistent DB.
