"""Tests for schema extraction, date parsing, confidence scoring, and anti-hallucination rules."""

from src.extraction.extractor import StructuredEventExtractor, calculate_confidence, generate_event_slug
from src.extraction.fallback_parser import FallbackEventParser, parse_date_string
from src.ingestion.collector import RawFeedItem


def test_parse_date_string():
    assert parse_date_string("2026-11-20") == "2026-11-20"
    assert parse_date_string("November 20, 2026") == "2026-11-20"
    assert parse_date_string("20 Nov 2026") == "2026-11-20"
    assert parse_date_string("March 5, 2027") == "2027-03-05"
    assert parse_date_string("invalid string") is None
    assert parse_date_string(None) is None


def test_generate_event_slug():
    assert generate_event_slug("PyCon US 2026") == "pycon-us-2026"
    assert generate_event_slug("Agents Summit", start_date="2026-10-15") == "agents-summit-2026"
    assert generate_event_slug("SecOps 2027 World!") == "secops-2027-world"


def test_anti_hallucination_missing_fields_remain_none():
    """Verify that unstated dates and sponsorships are never fabricated."""
    raw_text = """
    # Minimal Tech Meetup
    Location: Boston, USA
    Topics: AI/ML
    Website: https://bostonai.org
    """
    item = RawFeedItem(source_url="https://bostonai.org", content_type="text", title="Minimal Tech Meetup", raw_text=raw_text)
    extractor = StructuredEventExtractor()
    event = extractor.extract(item)

    assert event is not None
    assert event.name == "Minimal Tech Meetup"
    # Unstated dates must be None
    assert event.start_date is None
    assert event.end_date is None
    # Unstated CFP must be None
    assert event.cfp is None
    # Unstated sponsorship must be empty
    assert event.sponsorship_tiers == []
    assert event.sponsorship_deadline is None


def test_full_extraction_with_tiers():
    raw_text = """
    # AI Engineering Summit 2026
    Website: https://aieng.org
    Dates: 2026-11-15 to 2026-11-17
    Location: San Francisco, USA
    Venue: Pier 27
    CFP Deadline: 2026-10-01
    CFP Portal: https://aieng.org/speak
    Topics: AI/ML, LLM, Cloud
    Gold Tier: $15,000
    Silver Tier: $7,500
    """
    item = RawFeedItem(source_url="https://aieng.org", content_type="text", title="AI Engineering Summit 2026", raw_text=raw_text)
    extractor = StructuredEventExtractor()
    event = extractor.extract(item)

    assert event is not None
    assert event.name == "AI Engineering Summit 2026"
    assert event.start_date == "2026-11-15"
    assert event.end_date == "2026-11-17"
    assert event.location.city == "San Francisco"
    assert event.cfp is not None
    assert event.cfp.deadline == "2026-10-01"
    assert len(event.sponsorship_tiers) == 2
    assert event.sponsorship_tiers[0].tier_name == "Gold"
    assert event.sponsorship_tiers[0].price_usd == 15000.0
    assert event.extraction_confidence >= 0.8
