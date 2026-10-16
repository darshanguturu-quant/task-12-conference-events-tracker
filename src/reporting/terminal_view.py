"""Rich terminal rendering for conference tracker, deadlines, and form drafts."""

from typing import List, Optional
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from src.models.event import ConferenceEvent
from src.models.submission import AutofillFormDraft, SubmissionStatus
from src.reminders.notifier import DeadlineReminder


def render_events_table(events: List[ConferenceEvent], console: Optional[Console] = None) -> None:
    """Render list of discovered conferences as a formatted table."""
    con = console or Console()

    table = Table(
        show_header=True,
        header_style="bold cyan",
        title=f"Discovered Conferences & Technical Events ({len(events)})",
        expand=True,
    )
    table.add_column("Event Name", style="bold white", ratio=3)
    table.add_column("Location", style="white", ratio=2)
    table.add_column("Event Dates", justify="center", ratio=2)
    table.add_column("Topics", style="dim", ratio=2)
    table.add_column("CFP Deadline", justify="center", ratio=2)
    table.add_column("Conf.", justify="center", ratio=1)

    for ev in events:
        date_str = ev.start_date or "TBD"
        if ev.end_date and ev.end_date != ev.start_date:
            date_str += f" to {ev.end_date[5:]}"

        cfp_str = "[dim]None[/dim]"
        if ev.cfp:
            if ev.cfp.deadline:
                cfp_str = f"[bold green]{ev.cfp.deadline}[/bold green]"
            else:
                cfp_str = f"[{ev.cfp.status}]"

        topics_str = ", ".join(ev.topics[:2]) if ev.topics else "General"
        conf_badge = f"{int(ev.extraction_confidence * 100)}%"

        table.add_row(
            f"{ev.name}\n[dim blue]{ev.website_url}[/dim blue]",
            ev.location.display_location,
            date_str,
            topics_str,
            cfp_str,
            conf_badge,
        )

    con.print()
    con.print(table)
    con.print()


def render_reminders_table(reminders: List[DeadlineReminder], console: Optional[Console] = None) -> None:
    """Render urgent and approaching deadline countdowns."""
    con = console or Console()

    table = Table(
        show_header=True,
        header_style="bold magenta",
        title=f"Conference & CFP Deadline Countdown ({len(reminders)})",
        expand=True,
    )
    table.add_column("Urgency", justify="center", ratio=1)
    table.add_column("Event", style="bold white", ratio=3)
    table.add_column("Deadline Type", justify="center", ratio=1)
    table.add_column("Deadline Date", justify="center", ratio=2)
    table.add_column("Days Left", justify="right", ratio=1)
    table.add_column("Action / Portal URL", style="dim blue", ratio=3)

    for r in reminders:
        if r.urgency == "URGENT":
            urg_style = "[bold white on red] URGENT [/]"
            days_style = f"[bold red]{r.days_remaining}d[/bold red]"
        elif r.urgency == "APPROACHING":
            urg_style = "[bold black on yellow] SOON [/]"
            days_style = f"[bold yellow]{r.days_remaining}d[/bold yellow]"
        else:
            urg_style = "[bold green]ACTIVE[/bold green]"
            days_style = f"[green]{r.days_remaining}d[/green]"

        table.add_row(
            urg_style,
            r.event_name,
            r.deadline_type,
            r.deadline_date,
            days_style,
            r.action_url,
        )

    con.print()
    con.print(table)
    con.print()


def render_draft_card(draft: AutofillFormDraft, console: Optional[Console] = None) -> None:
    """Render an autofilled application draft for human inspection."""
    con = console or Console()

    status_color = "yellow" if draft.status == SubmissionStatus.PENDING_HUMAN_APPROVAL else ("green" if draft.status == SubmissionStatus.SUBMITTED else "red")
    status_text = f"[{status_color}]{draft.status.value}[/{status_color}]"

    info_text = Text()
    info_text.append(f"Draft ID: {draft.draft_id} | Type: {draft.form_type.value}\n", style="bold cyan")
    info_text.append(f"Target Conference: {draft.event_name} (ID: {draft.event_id})\n", style="bold white")
    info_text.append(f"Status: ", style="bold")
    info_text.append(f"{draft.status.value}\n\n", style=f"bold {status_color}")

    fields_table = Table(show_header=True, header_style="bold blue", expand=True)
    fields_table.add_column("Field Name", style="bold cyan", ratio=1)
    fields_table.add_column("Autofilled Value", style="white", ratio=3)

    for k, v in draft.fields_mapped.items():
        v_str = str(v)
        if len(v_str) > 120:
            v_str = v_str[:117] + "..."
        fields_table.add_row(k.replace("_", " ").title(), v_str)

    footer = "\n"
    if draft.status == SubmissionStatus.PENDING_HUMAN_APPROVAL:
        footer += (
            f"[bold yellow]HUMAN APPROVAL REQUIRED:[/] To approve and release this submission, run:\n"
            f"[bold green]python src/main.py submit --draft-id {draft.draft_id} --approver \"Your Name\" --confirm[/bold green]"
        )
    elif draft.status == SubmissionStatus.SUBMITTED:
        footer += f"[bold green][OK] SUBMITTED by {draft.human_approver} at {draft.approved_at}[/bold green]"

    con.print(
        Panel(
            fields_table,
            title=f"[bold white]Application Form Draft: {draft.draft_id}[/bold white]",
            subtitle=footer,
            border_style=status_color,
        )
    )
