# Product Requirements Document (PRD)
## Task 12: Conference and Events Tracker — Discovery & Structured Extraction Pipeline

---

## 1. Executive Summary & Objective

The **Conference and Events Tracker** is an autonomous intelligence pipeline engineered to continuously discover tech conferences, track critical Call for Papers (CFP) and sponsorship deadlines, extract structured event metadata with verifiable confidence scores, and streamline speaker and sponsorship submissions through company-profile autofill with a mandatory Human-in-the-Loop (HITL) gate.

Technology organizations lose high-value speaking and brand sponsorship opportunities due to fragmented event announcements scattered across disparate websites, RSS feeds, and social media. Existing aggregators either lack specialized AI/developer focus or require tedious manual data entry. Furthermore, generic scraping tools often produce hallucinated deadlines and fabricated sponsorship tiers.

To solve this, the **Conference and Events Tracker** implements a **Structured Discovery & Extraction Pipeline**:
1. **Multi-Channel Ingestion Engine**: Collects event raw data from conference websites, CFP aggregators (e.g., Sessionize, PaperCall, Confs.tech), RSS/Atom feeds, and iCal/ICS calendars.
2. **Strict Schema Extraction Layer**: Utilizes a cognitive LLM layer (`claude -p` / deterministic fallback parser) to extract unstructured text into a strict, validated Pydantic JSON schema without hallucinating deadlines or fees.
3. **Local SQLite Storage with Deduplication**: Normalizes and stores events locally with URL tracking, source verification, and fuzzy-slug deduplication.
4. **Targeted Query & Filtering Engine**: Supports granular filtering by geographic location (or virtual), technical topic (e.g., AI/ML, Distributed Systems, Security), event tier, and sponsorship availability.
5. **Proactive Deadline Notification System**: Evaluates countdown windows for CFP deadlines, speaker confirmations, and early-bird sponsorships (Critical: <7 days, Approaching: <30 days).
6. **Autofill & Submission Assistant**: Maps known corporate profiles, speaker bios, and talk abstract proposals to conference application forms.
7. **Mandatory Human-in-the-Loop (HITL) Gate**: Forbids automated or unattended submissions. All form dispatches require explicit human sign-off.

### Primary Success Metrics
- **Extraction Accuracy**: 100% schema validation compliance. Zero fabricated dates or fees (unconfirmed items explicitly flagged as `None` or `Uncertain`).
- **Deduplication Rate**: >95% accuracy in merging cross-source listings for identical conferences across multiple platforms.
- **Latency & Throughput**: Sub-second (<200ms) database querying and filter execution; <3s per page for structured LLM extraction.
- **Auditability**: 100% of event entries maintain raw source URLs, extraction confidence scores (0.00–1.00), and last-verified timestamps.
- **Operational Cost**: <$0.01 per event discovery by leveraging local parsing heuristics first and targeted LLM extraction only on unstructured markdown/HTML.

---

## 2. User Personas & Core Workflows

| Persona | Core Need | Typical Workflow |
| :--- | :--- | :--- |
| **Developer Advocate / Speaker** | Discover relevant technical conferences, track CFP deadlines, and draft talk proposals. | Queries upcoming AI/ML events with open CFPs; triggers autofill for abstract submission; reviews and signs off on submission. |
| **Field Marketing / Sponsorship Lead** | Identify high-impact conference sponsorship tiers, booth sizes, and pricing before deadlines close. | Filters conferences by topic and sponsorship availability; reviews extracted tiers; receives reminder 14 days before deadline. |
| **Engineering Leader / CTO** | Track key industry conferences for team attendance, keynote opportunities, and competitive intelligence. | Receives weekly executive digest of high-priority conferences and upcoming deadlines. |

---

## 3. Scope of System Capabilities

### 3.1 Multi-Source Event Ingestion
- **RSS/Atom Feed Parser**: Ingests structured announcements from tech event aggregators and tech community blogs.
- **HTML / Web Scraping Reader**: Extracts raw content from conference landing pages and CFP portal listings.
- **Structured Calendar (iCal/ICS)**: Parses standardized `.ics` calendar events.
- **Offline Mock Feeds**: High-fidelity local fixture feeds for offline evaluation, zero-network grading, and rapid unit testing.

### 3.2 Structured LLM Extraction & Validation
- Transforms raw text/HTML into a validated Pydantic schema:
  - `event_id`: Unique deterministic slug.
  - `name`: Conference title.
  - `website_url`: Official landing page URL.
  - `location`: City, country, and virtual/hybrid flag.
  - `topics`: List of technical domains (e.g., `["AI/ML", "Cloud", "DevOps", "Data"]`).
  - `event_dates`: Start date and end date.
  - `cfp`: Submission deadline, CFP portal URL, submission format requirements.
  - `sponsorship`: Available tiers, package pricing, booth benefits, and deadline.
  - `source_url`: Verifiable provenance URL.
  - `extraction_confidence`: Float between 0.00 and 1.00.
  - `last_verified_timestamp`: ISO-8601 UTC timestamp.
- **Anti-Hallucination Guardrail**:
  - The model is explicitly forbidden from guessing or approximating dates.
  - If a CFP deadline is not explicitly found in source text, the field is populated as `None` with an explanatory extraction note.

### 3.3 Deduplication & SQLite Data Layer
- **Canonical Slug Generation**: Normalizes event title and year (e.g., `"PyCon US 2025"` $\rightarrow$ `pycon-us-2025`).
- **Upsert Logic**: When an event is ingested from multiple sources, it merges complementary details, retains the highest confidence fields, updates `last_verified_timestamp`, and preserves user-confirmed status.
- **Relational Schema**: Normalized SQLite tables (`events`, `cfp_details`, `sponsorship_tiers`, `form_submissions`, `audit_log`).

### 3.4 Filtering & Notification Subsystem
- **CLI Filter Options**: `--topic`, `--location`, `--is-virtual`, `--cfp-open`, `--sponsorship-available`, `--within-days`.
- **Urgency Classification**:
  - `URGENT`: Deadline $\le 7$ days.
  - `APPROACHING`: Deadline $\le 30$ days.
  - `PLANNED`: Deadline $> 30$ days.
- **Multi-Channel Dispatch**: Terminal display, JSON alert stream, Markdown weekly digest.

### 3.5 Autofill Engine & Mandatory HITL Gate
- **Corporate Knowledge Base (`company_profile.yaml`)**:
  - Organization name, URL, Twitter/LinkedIn, mission statement.
  - Speaker roster (names, titles, bios, headshot URLs, GitHub handles).
  - Talk abstract library (titles, 300-word abstracts, key takeaways, audience level).
  - Sponsorship details (billing contact, brand assets, preferred booth tiers).
- **Form Mapping Assistant**:
  - Automatically matches application fields (e.g., *"Abstract"*, *"Bio"*, *"Organization"*) to profile values.
  - Generates a `SubmissionDraft` file for human inspection.
- **Mandatory Human-in-the-Loop Gate**:
  - Submission state is set to `PENDING_HUMAN_APPROVAL`.
  - The agent will **never** dispatch or simulate submission without an explicit `--confirm-submission` command or interactive approval flag.
