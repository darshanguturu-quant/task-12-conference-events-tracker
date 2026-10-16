"""Pytest fixtures for Conference and Events Tracker."""

from pathlib import Path
import pytest

from src.config import Settings
from src.models.event import CFPDetails, ConferenceEvent, LocationInfo, SponsorshipTier
from src.models.profile import CompanyProfile, SpeakerProfile, TalkAbstractProposal
from src.sample_feeds import generate_sample_feeds
from src.storage.database import DatabaseManager
from src.storage.repository import EventRepository


@pytest.fixture
def temp_db(tmp_path: Path) -> EventRepository:
    """Provide isolated SQLite database repository."""
    db_file = tmp_path / "test_events.db"
    db_mgr = DatabaseManager(db_file)
    return EventRepository(db_mgr)


@pytest.fixture
def sample_feeds_dir(tmp_path: Path) -> Path:
    """Generate sample conference feed files in a temporary directory."""
    feeds_dir = tmp_path / "feeds"
    generate_sample_feeds(feeds_dir)
    return feeds_dir


@pytest.fixture
def mock_profile() -> CompanyProfile:
    """Provide structured mock company profile."""
    return CompanyProfile(
        name="Test Corp",
        legal_name="Test Corp Inc.",
        website="https://testcorp.io",
        domain="testcorp.io",
        contact_email="events@testcorp.io",
        mission="Advancing robust autonomous software.",
        industry="AI / Software",
        company_size="10-50",
        speakers=[
            SpeakerProfile(
                id="spk-1",
                name="Jane Doe",
                title="Lead AI Engineer",
                email="jane@testcorp.io",
                bio="Jane is an expert in LLM orchestration.",
                github="janedoe",
                expertise_tags=["AI/ML", "LLM"],
            )
        ],
        talk_proposals=[
            TalkAbstractProposal(
                id="talk-1",
                title="Building Resilient Multi-Agent Mesh",
                speaker_id="spk-1",
                category="AI/ML",
                abstract="Technical discussion on agent fault-tolerance.",
                audience_level="Advanced",
                duration_minutes=30,
                key_takeaways=["State isolation", "Audit trails"],
            )
        ],
    )


@pytest.fixture
def mock_event() -> ConferenceEvent:
    """Provide structured mock conference event."""
    return ConferenceEvent(
        event_id="ai-world-2026",
        name="AI World Summit 2026",
        website_url="https://aiworld2026.org",
        location=LocationInfo(city="San Francisco", country="USA", is_virtual=False),
        topics=["AI/ML", "Cloud"],
        event_type="Summit",
        start_date="2026-11-20",
        end_date="2026-11-22",
        cfp=CFPDetails(
            cfp_url="https://aiworld2026.org/cfp",
            deadline="2026-10-25",
            status="OPEN",
            submission_format="Talk abstract",
        ),
        sponsorship_tiers=[
            SponsorshipTier(tier_name="Gold", price_usd=10000.0, perks=["Booth", "Passes"])
        ],
        source_url="https://aiworld2026.org",
        extraction_confidence=1.0,
        last_verified_timestamp="2026-10-15T00:00:00Z",
    )
