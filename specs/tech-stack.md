# Technology Stack Specification
## Task 12: Conference and Events Tracker — Discovery & Structured Extraction Pipeline

---

## 1. Core Architecture Principles

1. **Structured Extraction**: Strict Pydantic contracts guarantee that all extracted event information complies with strict type definitions.
2. **Anti-Hallucination Invariant**: Unverified deadlines and sponsorship prices are never fabricated or guessed; missing data is explicitly recorded as `None`.
3. **Local & Autonomous**: Operates entirely with local SQLite storage (`events.db`) and local YAML configurations. No external server infrastructure required.
4. **Mandatory Human-in-the-Loop Gate**: Form submissions require affirmative human approval; unattended submissions are programmatically blocked.
5. **Pluggable Cognitive Layer**: Communicates via `claude -p` leveraging `CLAUDE_KEY` with a robust deterministic fallback parser for offline testing.

---

## 2. Component Technologies

| Layer | Library / Tool | Version | Purpose |
| :--- | :--- | :--- | :--- |
| **Language** | Python | 3.10+ | Primary runtime environment |
| **Data Validation** | `pydantic` | >= 2.5.0 | Strict schemas for events, CFPs, sponsorships, and autofill drafts |
| **Database** | `sqlite3` | Standard Library | Zero-overhead, embedded relational database for event deduplication and queries |
| **Feed / HTML Parsing** | `beautifulsoup4` | >= 4.12.0 | Clean extraction of unstructured text and metadata from HTML listings |
| **CLI & Formatting** | `typer` | >= 0.9.0 | Command-line interface with subcommands and filter arguments |
| **Terminal Output** | `rich` | >= 13.0.0 | High-contrast conference calendars, urgency badges, and summary panels |
| **Configuration** | `pyyaml` | >= 6.0.1 | Company profile knowledge base, speaker bios, and notification thresholds |
| **Digest Templating** | `jinja2` | >= 3.1.2 | Markdown digest and email-ready report generation |
| **LLM Interface** | `subprocess` / `shlex` | Standard Library | Invoking `claude -p` using `CLAUDE_KEY` environment variable |
| **Audit Logging** | `hashlib` / `json` | Standard Library | Append-only event tracking and decision audit trail |
| **Testing** | `pytest`, `pytest-cov` | >= 7.4.0 | Unit, property, extraction accuracy, and CLI integration tests |

---

## 3. Directory Layout

```
task-12-conference-events-tracker/
├── README.md
├── run.yaml
├── requirements.txt
├── config/
│   ├── company_profile.yaml       # Corporate speaker roster and abstract proposals
│   └── tracker_config.yaml        # Notification horizons and default topics
├── data/
│   ├── sample_feeds/              # Offline mock HTML/RSS/JSON feeds for testing
│   │   ├── ai_conf_sample.html
│   │   ├── tech_events_feed.json
│   │   └── confs_cfp_feed.xml
│   └── events.db                  # Local SQLite database (auto-created)
├── docs/
│   ├── README.md                  # Executive summary and 5-minute presentation writeup
│   └── architecture.md            # Extended architectural documentation
├── specs/
│   ├── prd.md                     # Product requirements document
│   ├── tech-stack.md              # Technology stack specification
│   ├── architecture.md            # System architecture and data flow
│   ├── rules.md                   # Development rules and invariants
│   ├── implementation.md          # Phased implementation plan
│   └── progress.md                # Task tracking and milestone status
├── src/
│   ├── __init__.py
│   ├── main.py                    # Typer CLI entrypoint
│   ├── config.py                  # Settings and company profile loader
│   ├── models/                    # Pydantic schemas
│   │   ├── __init__.py
│   │   ├── event.py               # Conference, CFP, and Sponsorship schemas
│   │   ├── profile.py             # Company, Speaker, and Talk Proposal models
│   │   └── submission.py          # Autofill form draft and HITL models
│   ├── ingestion/                 # Discovery & Feed ingestion
│   │   ├── __init__.py
│   │   ├── collector.py           # Multi-feed collector (HTML, JSON, RSS/XML)
│   │   └── html_cleaner.py        # Text & DOM sanitizer
│   ├── extraction/                # Cognitive extraction layer
│   │   ├── __init__.py
│   │   ├── extractor.py           # LLM structured extraction coordinator
│   │   ├── claude_runner.py       # `claude -p` CLI runner
│   │   └── fallback_parser.py     # Deterministic regex/heuristic fallback parser
│   ├── storage/                   # SQLite database layer
│   │   ├── __init__.py
│   │   ├── database.py            # SQLite schema migrations and connection manager
│   │   ├── repository.py          # CRUD operations, deduplication, and queries
│   │   └── deduplicator.py        # Slug normalization & cross-source entity merging
│   ├── reminders/                 # Deadline notification engine
│   │   ├── __init__.py
│   │   └── notifier.py            # Countdown evaluator, urgency tiers, digest generator
│   ├── autofill/                  # Application form assistant
│   │   ├── __init__.py
│   │   ├── mapper.py              # Company profile -> conference form field mapper
│   │   └── hitl_gate.py           # Human-in-the-loop approval verification
│   └── reporting/                 # Presentation and rendering
│       ├── __init__.py
│       ├── terminal_view.py       # Rich table and card rendering
│       └── markdown_export.py     # Markdown digest export
└── tests/
    ├── __init__.py
    ├── conftest.py                # Fixtures and test feeds
    ├── test_ingestion.py          # Feed collector and HTML cleaner tests
    ├── test_extraction.py         # Schema extraction & anti-hallucination tests
    ├── test_storage.py            # SQLite deduplication and query tests
    ├── test_reminders.py          # Deadline countdown and urgency tests
    ├── test_autofill.py           # Profile mapping and HITL gate tests
    └── test_cli.py                # CLI commands end-to-end integration tests
```
