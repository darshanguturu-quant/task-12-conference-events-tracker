"""Markdown digest and executive calendar export for Conference Events Tracker."""

from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional
from src.models.event import ConferenceEvent
from src.reminders.notifier import DeadlineReminder


def generate_markdown_digest(
    events: List[ConferenceEvent],
    reminders: List[DeadlineReminder],
    output_path: Optional[Path] = None,
) -> str:
    """Generate professional Markdown conference intelligence digest."""
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    # Reminders section
    reminder_rows = ""
    if reminders:
        for r in reminders:
            reminder_rows += (
                f"| **{r.urgency}** | [{r.event_name}]({r.action_url}) | "
                f"{r.deadline_type} | `{r.deadline_date}` | **{r.days_remaining} days** |\n"
            )
    else:
        reminder_rows = "| - | None | - | - | All deadlines within safe horizon |\n"

    # Conferences section
    event_rows = ""
    for ev in events:
        loc = ev.location.display_location
        dates = ev.start_date or "TBD"
        if ev.end_date and ev.end_date != ev.start_date:
            dates += f" to {ev.end_date}"
        cfp_dl = ev.cfp.deadline if (ev.cfp and ev.cfp.deadline) else (f"[{ev.cfp.status}]" if ev.cfp else "None")
        spon_count = len(ev.sponsorship_tiers)
        topics = ", ".join(ev.topics[:2])

        event_rows += (
            f"| [{ev.name}]({ev.website_url}) | {loc} | {dates} | "
            f"{topics} | `{cfp_dl}` | {spon_count} Tiers | {int(ev.extraction_confidence*100)}% |\n"
        )

    md = f"""# Conference & Technical Events Intelligence Digest
**Generated:** {now_str}  
**Tracked Events:** {len(events)} | **Active Reminders:** {len(reminders)}  
**Database:** Local SQLite (`events.db`) with Verified Provenance  

---

## 1. Priority Deadline Countdown & Action Items

| Urgency | Event | Deadline Type | Date | Days Left |
| :---: | :--- | :---: | :---: | :---: |
{reminder_rows}

---

## 2. Monitored Conferences Directory

| Conference | Location | Dates | Topics | CFP Deadline | Sponsorship | Conf. |
| :--- | :--- | :---: | :--- | :---: | :---: | :---: |
{event_rows}

---

## 3. Human-in-the-Loop Governance Notice

All speaker submissions, CFP proposals, and corporate sponsorships tracked by this pipeline adhere to a strict **Human-in-the-Loop (HITL)** governance gate. Form autofill creates review drafts locally; no external network submission occurs without affirmative human authorization.
"""

    if output_path:
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(md, encoding="utf-8")

    return md
