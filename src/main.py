"""Main Typer CLI Entrypoint for Conference and Events Tracker."""

import json
from pathlib import Path
import sys
from typing import Optional

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from rich.console import Console
import typer

from src.autofill.hitl_gate import HumanInTheLoopGate
from src.autofill.mapper import FormAutofillMapper
from src.config import Settings
from src.extraction.extractor import StructuredEventExtractor
from src.ingestion.collector import FeedCollector
from src.models.submission import FormType, SubmissionStatus
from src.reminders.notifier import DeadlineNotifier
from src.reporting.markdown_export import generate_markdown_digest
from src.reporting.terminal_view import (
    render_draft_card,
    render_events_table,
    render_reminders_table,
)
from src.sample_feeds import generate_sample_feeds
from src.storage.database import DatabaseManager
from src.storage.repository import EventRepository

app = typer.Typer(
    name="conference-events-tracker",
    help="Autonomous Conference & Events Intelligence Pipeline with Structured Extraction and HITL Gate.",
    add_completion=False,
)
console = Console()


def _get_services(db_path_override: Optional[Path] = None):
    settings = Settings()
    if db_path_override is not None and isinstance(db_path_override, (str, Path)):
        db_path = Path(db_path_override)
    else:
        db_path = settings.db_path

    db_mgr = DatabaseManager(db_path)
    repo = EventRepository(db_mgr)
    return settings, repo


@app.command()
def seed_sample(
    sample_dir: Path = typer.Option(
        Path("data/sample_feeds"),
        "--sample-dir",
        "-s",
        help="Directory to generate sample conference feeds.",
    ),
) -> None:
    """Generate high-fidelity offline sample feeds and ingest them into SQLite."""
    console.print(f"[dim]Generating offline sample feeds in {sample_dir}...[/dim]")
    files = generate_sample_feeds(sample_dir)
    console.print(f"[bold green][OK] Generated {len(files)} sample feed files.[/bold green]")

    # Run discovery on the generated feeds
    discover(source=sample_dir, db_path=None)


@app.command()
def discover(
    source: Path = typer.Option(
        Path("data/sample_feeds"),
        "--source",
        "-s",
        help="File or directory of HTML/JSON/RSS feeds to ingest.",
    ),
    db_path: Optional[Path] = typer.Option(
        None,
        "--db-path",
        help="Path to SQLite database file.",
    ),
) -> None:
    """Ingest feeds, extract structured conference metadata, and upsert into SQLite."""
    # Auto-seed if default source path does not exist
    if str(source) == "data/sample_feeds" and not source.exists():
        console.print("[dim]Default sample feeds missing. Generating them automatically...[/dim]")
        generate_sample_feeds(source)

    if not source.exists():
        console.print(f"[bold red]Error: Source path '{source}' not found.[/bold red]")
        raise typer.Exit(code=1)

    settings, repo = _get_services(db_path)
    collector = FeedCollector()

    if source.is_dir():
        items = collector.collect_from_directory(source)
    else:
        items = collector.collect_from_file(source)

    console.print(f"[bold cyan]Discovered {len(items)} feed document(s) from {source}. Extracting...[/bold cyan]")

    extractor = StructuredEventExtractor()
    new_count = 0
    merged_count = 0

    for item in items:
        event = extractor.extract(item)
        if event:
            is_new, saved = repo.upsert_event(event)
            if is_new:
                new_count += 1
                console.print(f"  [green]+ Added new event:[/] [bold]{saved.name}[/] ({saved.event_id})")
            else:
                merged_count += 1
                console.print(f"  [yellow]~ Merged existing event:[/] [bold]{saved.name}[/] ({saved.event_id})")

    console.print(
        f"\n[bold green][OK] Discovery complete: {new_count} new event(s) added, "
        f"{merged_count} event(s) deduplicated and merged.[/bold green]\n"
    )


@app.command()
def list_events(
    topic: Optional[str] = typer.Option(None, "--topic", "-t", help="Filter by topic tag (e.g. 'AI/ML', 'Cloud')."),
    location: Optional[str] = typer.Option(None, "--location", "-l", help="Filter by city, country, or venue."),
    is_virtual: Optional[bool] = typer.Option(None, "--is-virtual", help="Filter virtual or in-person events."),
    cfp_open: bool = typer.Option(False, "--cfp-open", help="Show only conferences with active CFP."),
    within_days: Optional[int] = typer.Option(None, "--within-days", help="Show events occurring within N days."),
    db_path: Optional[Path] = typer.Option(None, "--db-path", help="Path to SQLite database."),
) -> None:
    """Query and display tracked conferences matching criteria."""
    settings, repo = _get_services(db_path)
    events = repo.list_events(
        topic=topic,
        location=location,
        is_virtual=is_virtual,
        cfp_open_only=cfp_open,
        within_days=within_days,
    )
    render_events_table(events, console)


@app.command()
def reminders(
    urgent_days: Optional[int] = typer.Option(None, "--urgent-days", help="Urgent threshold in days (default: 7)."),
    export_md: Optional[Path] = typer.Option(None, "--export-md", help="Export reminders digest to Markdown file."),
    export_json: Optional[Path] = typer.Option(None, "--export-json", help="Export reminders as JSON."),
    db_path: Optional[Path] = typer.Option(None, "--db-path", help="Path to SQLite database."),
) -> None:
    """Evaluate and display approaching CFP and conference deadlines."""
    settings, repo = _get_services(db_path)
    events = repo.list_events()

    notifier = DeadlineNotifier(
        urgent_threshold_days=urgent_days or settings.urgent_threshold_days,
        approaching_threshold_days=settings.approaching_threshold_days,
    )
    rems = notifier.evaluate_reminders(events)

    render_reminders_table(rems, console)

    if export_md:
        generate_markdown_digest(events, rems, output_path=export_md)
        console.print(f"[bold green][OK] Markdown digest saved to:[/] {export_md}")

    if export_json:
        payload = [
            {
                "event_id": r.event_id,
                "event_name": r.event_name,
                "deadline_type": r.deadline_type,
                "deadline_date": r.deadline_date,
                "days_remaining": r.days_remaining,
                "urgency": r.urgency,
                "action_url": r.action_url,
                "message": r.message,
            }
            for r in rems
        ]
        export_json.parent.mkdir(parents=True, exist_ok=True)
        with open(export_json, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)
        console.print(f"[bold green][OK] JSON reminders saved to:[/] {export_json}")


@app.command()
def autofill(
    event_id: str = typer.Option(..., "--event-id", "-e", help="Canonical ID of target conference."),
    form_type: str = typer.Option("cfp", "--type", help="Form type: 'cfp' or 'sponsorship'."),
    speaker: Optional[str] = typer.Option(None, "--speaker", help="Speaker ID from company profile."),
    talk: Optional[str] = typer.Option(None, "--talk", help="Talk proposal ID from company profile."),
    tier: Optional[str] = typer.Option(None, "--tier", help="Sponsorship tier name (e.g. 'Silver')."),
    db_path: Optional[Path] = typer.Option(None, "--db-path", help="Path to SQLite database."),
) -> None:
    """Autofill conference application form using company profile knowledge base."""
    settings, repo = _get_services(db_path)
    event = repo.get_event(event_id)
    if not event:
        console.print(f"[bold red]Error: Conference with ID '{event_id}' not found.[/bold red]")
        raise typer.Exit(code=1)

    mapper = FormAutofillMapper(settings.company_profile)
    if form_type.lower() == "sponsorship":
        draft = mapper.build_sponsorship_draft(event, requested_tier=tier)
    else:
        draft = mapper.build_cfp_draft(event, speaker_id=speaker, talk_id=talk)

    repo.save_draft(draft)
    render_draft_card(draft, console)


@app.command()
def review_draft(
    draft_id: str = typer.Option(..., "--draft-id", "-d", help="ID of the form draft to inspect."),
    db_path: Optional[Path] = typer.Option(None, "--db-path", help="Path to SQLite database."),
) -> None:
    """Inspect an existing application form draft."""
    settings, repo = _get_services(db_path)
    draft = repo.get_draft(draft_id)
    if not draft:
        console.print(f"[bold red]Error: Draft with ID '{draft_id}' not found.[/bold red]")
        raise typer.Exit(code=1)

    render_draft_card(draft, console)


@app.command()
def submit(
    draft_id: str = typer.Option(..., "--draft-id", "-d", help="ID of the draft to approve."),
    approver: str = typer.Option(..., "--approver", "-a", help="Full name or email of human authorizer."),
    confirm: bool = typer.Option(
        False,
        "--confirm",
        help="Affirmative confirmation flag required by Human-in-the-Loop policy.",
    ),
    notes: Optional[str] = typer.Option(None, "--notes", help="Optional review notes or sign-off comment."),
    db_path: Optional[Path] = typer.Option(None, "--db-path", help="Path to SQLite database."),
) -> None:
    """Approve and release an application draft under Human-in-the-Loop governance."""
    # Mandatory HITL Guardrail check
    if not confirm:
        console.print(
            "\n[bold red][BLOCKED] Human-in-the-Loop Policy Enforced:[/bold red]\n"
            "Unattended or unconfirmed submissions are strictly forbidden.\n"
            f"To release this submission, you must pass the [bold green]--confirm[/bold green] flag:\n\n"
            f"  python src/main.py submit --draft-id {draft_id} --approver \"{approver}\" --confirm\n"
        )
        raise typer.Exit(code=1)

    settings, repo = _get_services(db_path)
    success, msg, updated = HumanInTheLoopGate.approve_and_submit(
        draft_id=draft_id,
        approver_identity=approver,
        repo=repo,
        notes=notes,
    )

    if success and updated:
        console.print(f"\n[bold green][OK] {msg}[/bold green]\n")
        render_draft_card(updated, console)
    else:
        console.print(f"[bold red]Submission Failed:[/] {msg}")
        raise typer.Exit(code=1)


@app.command()
def export_digest(
    export_md: Path = typer.Option(
        Path("reports/events_digest.md"),
        "--export-md",
        "-m",
        help="Path to save Markdown digest.",
    ),
    db_path: Optional[Path] = typer.Option(None, "--db-path", help="Path to SQLite database."),
) -> None:
    """Export comprehensive Markdown conference and deadline digest."""
    settings, repo = _get_services(db_path)
    events = repo.list_events()
    notifier = DeadlineNotifier(
        urgent_threshold_days=settings.urgent_threshold_days,
        approaching_threshold_days=settings.approaching_threshold_days,
    )
    rems = notifier.evaluate_reminders(events)

    generate_markdown_digest(events, rems, output_path=export_md)
    console.print(f"[bold green][OK] Conference digest successfully exported to:[/] {export_md}")


def main():
    if sys.platform == "win32" and hasattr(sys.stdout, "buffer"):
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")
    app()


if __name__ == "__main__":
    main()
