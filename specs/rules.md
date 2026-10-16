# Project Development Rules & Constraints
## Task 12: Conference and Events Tracker — Discovery & Structured Extraction Pipeline

---

## 1. Cardinal Architectural Constraints

### Rule 1: Anti-Hallucination & Provenance Invariant
- Under **NO** circumstances should the LLM or any extractor invent, extrapolate, or fabricate conference dates, CFP deadlines, ticket prices, or sponsorship tiers.
- If a deadline or sponsorship tier is not explicitly verified in the ingested text/source, it **MUST** remain `None` / `null`.
- Every extracted event must retain its `source_url`, `extraction_confidence` score (0.00–1.00), and `last_verified_timestamp`.
- Uncertain extractions (confidence < 0.70) must be visually flagged as `UNCERTAIN` in dashboards and reports.

### Rule 2: Mandatory Human-in-the-Loop (HITL) Gate for Submissions
- Automated or unconfirmed submissions to external CFP portals or sponsorship forms are **strictly prohibited**.
- Form autofill creates a `DRAFT` or `PENDING_HUMAN_APPROVAL` artifact.
- A submission can only be marked as `SUBMITTED` when explicit, affirmative human approval is supplied (e.g., via `--confirm` CLI flag or explicit interactive confirmation).
- All approval decisions and reviewer timestamps must be logged in the immutable audit trail.

### Rule 3: Absolute Task Isolation
- All code, dependencies, data files, configurations, tests, and documentation for Task 12 must reside strictly within `task-12-conference-events-tracker/`.
- Never modify, import from, overwrite, or delete files belonging to root (Task 9) or other subdirectories (e.g., `task-10-timecard-curator/`, `task-11-burn-rate-monitor/`).
- Task 12 must be fully self-contained and run cleanly from a fresh checkout of its own repository.

### Rule 4: Zero External Database Overhead
- Do not require PostgreSQL, MySQL, Redis, or external cloud databases.
- Store all relational data in local SQLite (`data/events.db`) using the Python standard library `sqlite3`.
- Guarantees instant setup, 100% portability, and clean execution in automated grading environments.

### Rule 5: Offline Testability & Fallback Resilience
- The system must function completely and pass all unit/integration tests even when offline or when `claude` CLI / `CLAUDE_KEY` is unavailable.
- Provide a robust deterministic fallback parser for structured event extraction from HTML and RSS feeds.
- Include offline sample feeds in `data/sample_feeds/` for evaluation and testing.

### Rule 6: Non-Interactive, Idempotent Execution in `run.yaml`
- In accordance with AIntropy grading constraints, all commands defined in `run.yaml` (`setup_commands`, `run_commands`, `test_commands`) must be strictly non-interactive and idempotent.
- CLI must support flags such as `--non-interactive`, `--sample-feeds`, `--export-json`, and `--export-md`.

### Rule 7: Data Deduplication & Entity Identity
- Events must be deduplicated across disparate feeds using canonical title-year slugs and canonical URLs.
- Cross-feed updates must perform non-destructive merges (upserts), preserving existing manual edits and adding newly discovered attributes.
