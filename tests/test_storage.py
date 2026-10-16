"""Tests for SQLite persistence, complex filters, and cross-source deduplication."""

from src.models.event import CFPDetails, ConferenceEvent, LocationInfo, SponsorshipTier
from src.storage.deduplicator import EventDeduplicator, extract_domain
from src.storage.repository import EventRepository


def test_extract_domain():
    assert extract_domain("https://www.pycon.org/2026/about") == "pycon.org"
    assert extract_domain("http://aiworld.net/cfp") == "aiworld.net"
    assert extract_domain("file:///local/path") == ""


def test_event_deduplication_and_merging(temp_db: EventRepository, mock_event: ConferenceEvent):
    # 1. Save initial event
    is_new, saved = temp_db.upsert_event(mock_event)
    assert is_new
    assert saved.event_id == mock_event.event_id

    # 2. Ingest duplicate event with complementary sponsorship tiers
    duplicate_event = ConferenceEvent(
        event_id=mock_event.event_id,
        name="AI World Summit 2026 (Updated)",
        website_url="https://aiworld2026.org/home",
        location=LocationInfo(city="San Francisco", country="USA", venue="Moscone", is_virtual=True),
        topics=["AI/ML", "DevOps"],
        event_type="Summit",
        start_date="2026-11-20",
        end_date="2026-11-22",
        cfp=mock_event.cfp,
        sponsorship_tiers=[
            SponsorshipTier(tier_name="Platinum", price_usd=25000.0, perks=["Keynote"]),
        ],
        source_url="https://aggregator.com/events/123",
        extraction_confidence=1.0,
        last_verified_timestamp="2026-10-15T01:00:00Z",
    )

    is_new_dup, merged = temp_db.upsert_event(duplicate_event)
    assert not is_new_dup
    assert merged.event_id == mock_event.event_id

    # Verify merged properties
    reloaded = temp_db.get_event(mock_event.event_id)
    assert reloaded is not None
    # Merged tiers (Gold from initial + Platinum from duplicate)
    tier_names = [t.tier_name for t in reloaded.sponsorship_tiers]
    assert "Gold" in tier_names
    assert "Platinum" in tier_names
    # Merged topics
    assert "Cloud" in reloaded.topics
    assert "DevOps" in reloaded.topics


def test_list_events_filtering(temp_db: EventRepository):
    e1 = ConferenceEvent(
        event_id="e1-2026",
        name="AI Conf 2026",
        website_url="http://e1.com",
        location=LocationInfo(city="Boston", country="USA", is_virtual=False),
        topics=["AI/ML"],
        start_date="2026-11-01",
        cfp=CFPDetails(cfp_url="http://e1.com/cfp", deadline="2026-10-25", status="OPEN"),
        source_url="http://e1.com",
        last_verified_timestamp="2026-10-15T00:00:00Z",
    )
    e2 = ConferenceEvent(
        event_id="e2-2026",
        name="Cloud Native Summit",
        website_url="http://e2.com",
        location=LocationInfo(city="Berlin", country="Germany", is_virtual=True),
        topics=["Cloud", "DevOps"],
        start_date="2026-12-05",
        cfp=None,
        source_url="http://e2.com",
        last_verified_timestamp="2026-10-15T00:00:00Z",
    )

    temp_db.upsert_event(e1)
    temp_db.upsert_event(e2)

    # Filter by Topic
    ai_events = temp_db.list_events(topic="AI/ML")
    assert len(ai_events) == 1
    assert ai_events[0].name == "AI Conf 2026"

    # Filter by Location
    berlin_events = temp_db.list_events(location="Berlin")
    assert len(berlin_events) == 1
    assert berlin_events[0].name == "Cloud Native Summit"

    # Filter by Virtual
    virt_events = temp_db.list_events(is_virtual=True)
    assert len(virt_events) == 1
    assert virt_events[0].name == "Cloud Native Summit"

    # Filter by CFP open
    cfp_events = temp_db.list_events(cfp_open_only=True)
    assert len(cfp_events) == 1
    assert cfp_events[0].name == "AI Conf 2026"
