# System Architecture Document
## Task 12: Conference and Events Tracker — Discovery & Structured Extraction Pipeline

---

## 1. High-Level Architecture Overview

```mermaid
graph TD
    subgraph "1. Multi-Channel Ingestion"
        A1[Web Pages / HTML] --> B[HTML Sanitizer & DOM Parser]
        A2[RSS/Atom Feeds] --> B
        A3[JSON CFP Aggregators] --> B
        A4[Offline Sample Feeds] --> B
    end

    subgraph "2. Cognitive Extraction Layer"
        B --> C[Extraction Coordinator]
        C -->|1. Try Claude CLI| D1[Claude Runner 'claude -p']
        C -->|2. Fallback Heuristics| D2[Deterministic Pattern Parser]
        D1 & D2 --> E[Pydantic Schema Validator]
        E -->|Strict Check| F[Structured Conference Model]
    end

    subgraph "3. Storage & Deduplication (SQLite)"
        F --> G[Canonical Slug Generator]
        G --> H[Deduplicator & Upsert Engine]
        H --> I[(SQLite Database: events.db)]
    end

    subgraph "4. Discovery, Query & Reminders"
        I --> J[Query & Filter Engine]
        J --> K[Deadline Countdown Evaluator]
        K --> L[Urgency Classifier: Urgent / Approaching / Planned]
    end

    subgraph "5. Autofill & Mandatory HITL Gate"
        M[company_profile.yaml] --> N[Autofill Form Mapper]
        I --> N
        N --> O[SubmissionDraft: PENDING_APPROVAL]
        O --> P{Human Authorization Gate}
        P -->|Rejected / No Flag| Q[Draft Preserved Locally]
        P -->|Approved with --confirm| R[SUBMITTED State Recorded in Audit]
    end

    subgraph "6. Outputs & Presentation"
        L & J --> S1[Rich Interactive Terminal Dashboard]
        L & J --> S2[Markdown Conference & CFP Digest]
        O & R --> S3[Form Draft & Audit JSON Payload]
    end
```

---

## 2. Component Breakdown & Data Flow

### 2.1 Multi-Channel Ingestion Layer
- **Feed Ingestion**: Fetches unstructured announcements or raw HTML content from configured source URLs or local test fixtures.
- **HTML Sanitization**: Cleans boilerplate navigation, scripts, and CSS styling to produce a focused, token-efficient text representation preserving key headers, dates, and tables.

### 2.2 Cognitive Extraction & Anti-Hallucination Invariant
- Unstructured text is submitted to the extraction layer.
- **LLM Prompt Strategy**:
  - Requires strict JSON extraction complying with Pydantic model field names.
  - **Explicit Negative Guardrail**: *"If CFP deadlines, submission dates, or sponsorship tiers are not explicitly mentioned in the text, you must output null. Do not invent or estimate dates under any circumstance."*
- **Extraction Confidence**: Calculated based on completeness of core attributes (name, website, dates, CFP, location) and source clarity.
- **Provenance**: Records the exact `source_url` and `last_verified_timestamp` for every record.

### 2.3 Deduplication & SQLite Schema
- **Slug Generation**: Event names are normalized: lowercased, stripped of punctuation, and appended with year (e.g., `"pycon-us-2025"`).
- **Merge Strategy**:
  - If an existing event shares the same canonical slug or website domain, the record is updated rather than duplicated.
  - New fields (e.g., sponsorship packages discovered later) are merged into the existing event record.
  - Higher-confidence extractions overwrite lower-confidence attributes.

### 2.4 Query, Filter & Reminder Subsystem
- **Flexible Filtering**:
  - Filter by Topic: e.g., `--topic "AI/ML"`, `--topic "Cloud"`
  - Filter by Location / Virtual: `--location "San Francisco"`, `--is-virtual`
  - Filter by CFP Status: `--cfp-open`
  - Filter by Urgency Horizon: `--within-days 30`
- **Urgency Buckets**:
  - `URGENT`: Countdown $\le 7$ days (highlighted in red in terminal).
  - `APPROACHING`: Countdown $\le 30$ days (highlighted in yellow).
  - `ACTIVE`: Countdown $> 30$ days (highlighted in green).

### 2.5 Form Autofill & Human-in-the-Loop (HITL) Gate
- Matches fields in `company_profile.yaml`:
  - `speaker`: Selected speaker from company roster (Bio, Title, LinkedIn, GitHub).
  - `talk`: Selected talk abstract from company repository (Title, 300-word summary, key takeaways).
  - `organization`: Company name, size, website, mission statement.
- Generates a structured submission draft.
- **HITL Gate Security**:
  - Default status: `PENDING_HUMAN_APPROVAL`.
  - The CLI blocks form submission unless the user explicitly passes `--confirm` or selects interactive confirmation.
  - Full audit logging records the timestamp and identity of the approver.
