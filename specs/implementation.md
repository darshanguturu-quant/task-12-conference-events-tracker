# Implementation Plan
## Task 12: Conference and Events Tracker — Discovery & Structured Extraction Pipeline

---

## 1. Implementation Phases & Milestones

### Phase 1: Environment, Dependencies & Domain Schemas
- **Deliverables**:
  - `requirements.txt`: Minimal dependencies (`pydantic`, `typer`, `rich`, `beautifulsoup4`, `pyyaml`, `jinja2`, `pytest`, `pytest-cov`).
  - `src/config.py`: Settings loader for database path, notification horizons, and company profile.
  - `config/company_profile.yaml`: Corporate knowledge base (speaker profiles, talk abstracts, sponsorship preferences).
  - `config/tracker_config.yaml`: Deadline notification thresholds (7 days, 30 days) and default topic filters.
  - `src/models/event.py`: Strict Pydantic models for `ConferenceEvent`, `LocationInfo`, `CFPDetails`, `SponsorshipTier`.
  - `src/models/profile.py`: Models for `SpeakerProfile`, `TalkAbstractProposal`, `CompanyProfile`.
  - `src/models/submission.py`: Models for `AutofillFormDraft`, `SubmissionStatus`, `HITLApprovalRecord`.

### Phase 2: Multi-Feed Ingestion & Cognitive Extraction Layer
- **Deliverables**:
  - `src/ingestion/collector.py`: Multi-source collector reading HTML web pages, RSS/Atom feeds, and JSON arrays.
  - `src/ingestion/html_cleaner.py`: Boilerplate removal, table extraction, and text normalization.
  - `src/extraction/claude_runner.py`: Subprocess runner for `claude -p` using `CLAUDE_KEY`.
  - `src/extraction/fallback_parser.py`: Deterministic regex/pattern extractor for offline operations.
  - `src/extraction/extractor.py`: Structured extraction coordinator combining LLM and fallback with strict anti-hallucination validation.

### Phase 3: Local SQLite Storage & Deduplication Engine
- **Deliverables**:
  - `src/storage/database.py`: SQLite schema initialization, table creation, and connection pooling.
  - `src/storage/deduplicator.py`: Canonical slug generation (`pycon-us-2025`) and non-destructive entity merging.
  - `src/storage/repository.py`: CRUD operations, filtering by topic/location/dates/CFP, and provenance tracking.

### Phase 4: Query, Filter & Deadline Reminders
- **Deliverables**:
  - `src/reminders/notifier.py`: Deadline countdown calculator, urgency tier classification (`URGENT`, `APPROACHING`, `PLANNED`).
  - Notification dispatch to console, Markdown digest, and JSON alert streams.

### Phase 5: Form Autofill Engine & Mandatory HITL Gate
- **Deliverables**:
  - `src/autofill/mapper.py`: Form field mapper connecting `company_profile.yaml` to conference CFP/sponsorship requirements.
  - `src/autofill/hitl_gate.py`: Human-in-the-Loop gate enforcing that all submissions require explicit human sign-off (`--confirm`).

### Phase 6: Rich Reporting & Typer CLI
- **Deliverables**:
  - `src/reporting/terminal_view.py`: Rich visual terminal tables, urgency callouts, and conference detail cards.
  - `src/reporting/markdown_export.py`: Markdown weekly event digest and CFP calendar export.
  - `src/main.py`: Typer CLI with commands:
    - `discover`: Ingest feeds and extract events into SQLite.
    - `list-events`: Query events with filters (`--topic`, `--location`, `--cfp-open`, `--within-days`).
    - `reminders`: Show upcoming CFP and sponsorship deadlines.
    - `autofill`: Generate proposal submission draft from company profile.
    - `submit`: Affirmative human approval command to sign off on a submission.
    - `seed-sample`: Ingest offline sample feeds for immediate evaluation.

### Phase 7: Testing & Verification
- **Deliverables**:
  - `tests/test_ingestion.py`: Collector and cleaner tests.
  - `tests/test_extraction.py`: Schema validation, confidence scoring, and anti-hallucination guards.
  - `tests/test_storage.py`: SQLite migrations, deduplication, and complex filter queries.
  - `tests/test_reminders.py`: Urgency classifications and countdown math.
  - `tests/test_autofill.py`: Field mapping and HITL gate blocking/approval.
  - `tests/test_cli.py`: End-to-end integration tests for all Typer subcommands.

### Phase 8: Documentation, Sample Feeds & Submission Readiness
- **Deliverables**:
  - `data/sample_feeds/`: Diverse mock conference feeds for offline testing.
  - `docs/README.md`: 2-page executive writeup and 5-minute presentation slides.
  - `run.yaml`: Working, non-interactive, idempotent setup, run, and test commands.
