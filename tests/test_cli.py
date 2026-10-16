"""Integration tests for all Typer CLI commands."""

from pathlib import Path
from typer.testing import CliRunner
from src.main import app

runner = CliRunner()


def test_cli_help():
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "Conference & Events Intelligence Pipeline" in result.stdout


def test_cli_seed_and_discover(tmp_path: Path):
    db_file = tmp_path / "cli_events.db"
    feeds_dir = tmp_path / "feeds"

    # Seed sample
    seed_res = runner.invoke(app, ["seed-sample", "--sample-dir", str(feeds_dir)])
    assert seed_res.exit_code == 0
    assert "Generated 3 sample feed files" in seed_res.stdout

    # Run discovery into custom db
    disc_res = runner.invoke(app, ["discover", "--source", str(feeds_dir), "--db-path", str(db_file)])
    assert disc_res.exit_code == 0
    assert "Discovery complete" in disc_res.stdout


def test_cli_list_events_and_filters(tmp_path: Path):
    db_file = tmp_path / "cli_filter.db"
    feeds_dir = tmp_path / "feeds"

    runner.invoke(app, ["seed-sample", "--sample-dir", str(feeds_dir)])
    runner.invoke(app, ["discover", "--source", str(feeds_dir), "--db-path", str(db_file)])

    # List all
    list_all = runner.invoke(app, ["list-events", "--db-path", str(db_file)])
    assert list_all.exit_code == 0
    assert "Discovered Conferences" in list_all.stdout

    # List with topic filter
    list_topic = runner.invoke(app, ["list-events", "--topic", "AI/ML", "--db-path", str(db_file)])
    assert list_topic.exit_code == 0


def test_cli_reminders_and_export(tmp_path: Path):
    db_file = tmp_path / "cli_rem.db"
    feeds_dir = tmp_path / "feeds"
    md_out = tmp_path / "reminders.md"
    json_out = tmp_path / "reminders.json"

    runner.invoke(app, ["seed-sample", "--sample-dir", str(feeds_dir)])
    runner.invoke(app, ["discover", "--source", str(feeds_dir), "--db-path", str(db_file)])

    res = runner.invoke(
        app,
        [
            "reminders",
            "--export-md",
            str(md_out),
            "--export-json",
            str(json_out),
            "--db-path",
            str(db_file),
        ],
    )
    assert res.exit_code == 0
    assert md_out.exists()
    assert json_out.exists()


def test_cli_autofill_and_hitl_submission(tmp_path: Path):
    db_file = tmp_path / "cli_autofill.db"
    feeds_dir = tmp_path / "feeds"

    runner.invoke(app, ["seed-sample", "--sample-dir", str(feeds_dir)])
    runner.invoke(app, ["discover", "--source", str(feeds_dir), "--db-path", str(db_file)])

    # 1. Autofill draft
    af_res = runner.invoke(
        app,
        [
            "autofill",
            "--event-id",
            "cloudnative-con-2026",
            "--type",
            "cfp",
            "--db-path",
            str(db_file),
        ],
    )
    assert af_res.exit_code == 0
    assert "CFP-cloudnative-con-2026" in af_res.stdout

    # Extract draft ID from output
    import re
    draft_match = re.search(r"CFP-cloudnative-con-2026-[a-f0-9]+", af_res.stdout)
    assert draft_match is not None
    draft_id = draft_match.group(0)

    # 2. Attempt submit without --confirm (HITL Gate must block)
    block_res = runner.invoke(
        app,
        [
            "submit",
            "--draft-id",
            draft_id,
            "--approver",
            "Alice Chen",
            "--db-path",
            str(db_file),
        ],
    )
    assert block_res.exit_code == 1
    assert "Human-in-the-Loop Policy Enforced" in block_res.stdout

    # 3. Submit with --confirm (HITL Gate authorizes)
    submit_res = runner.invoke(
        app,
        [
            "submit",
            "--draft-id",
            draft_id,
            "--approver",
            "Alice Chen",
            "--confirm",
            "--db-path",
            str(db_file),
        ],
    )
    assert submit_res.exit_code == 0
    assert "successfully authorized" in submit_res.stdout
