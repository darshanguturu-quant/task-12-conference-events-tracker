"""Structured event extraction coordinator enforcing anti-hallucination guardrails."""

from datetime import datetime, timezone
import json
import re
from typing import Optional
from src.extraction.claude_runner import ClaudeExtractionRunner
from src.extraction.fallback_parser import FallbackEventParser
from src.ingestion.collector import RawFeedItem
from src.models.event import CFPDetails, ConferenceEvent, LocationInfo, SponsorshipTier


def generate_event_slug(name: str, start_date: Optional[str] = None) -> str:
    """Create a deterministic, URL-friendly canonical slug."""
    text = name.lower()
    # Replace non-alphanumeric with hyphens
    slug = re.sub(r"[^\w\s-]", "", text)
    slug = re.sub(r"[\s_]+", "-", slug).strip("-")

    # If year is not already in slug, extract from start_date
    if start_date and not re.search(r"202[4-9]", slug):
        year_match = re.search(r"202[4-9]", start_date)
        if year_match:
            slug = f"{slug}-{year_match.group(0)}"

    return slug or "unnamed-event"


def calculate_confidence(event_dict: dict) -> float:
    """Score extraction completeness without penalizing genuine missing data."""
    score = 0.0
    if event_dict.get("name") and event_dict["name"] != "Unnamed Technical Event":
        score += 0.25
    if event_dict.get("website_url"):
        score += 0.25
    if event_dict.get("start_date"):
        score += 0.25
    loc = event_dict.get("location", {})
    if loc.get("city") or loc.get("is_virtual"):
        score += 0.15
    if event_dict.get("cfp") or event_dict.get("sponsorship_tiers"):
        score += 0.10
    return round(min(score, 1.0), 2)


class StructuredEventExtractor:
    """Extracts structured conference events with strict validation and provenance tracking."""

    def __init__(self, runner: Optional[ClaudeExtractionRunner] = None):
        self.runner = runner or ClaudeExtractionRunner()

    def extract(self, item: RawFeedItem) -> Optional[ConferenceEvent]:
        """Convert a raw feed document into a validated ConferenceEvent."""
        extracted_dict = None

        # 1. Try Claude LLM Runner if available
        if self.runner.is_available:
            raw_json = self.runner.extract_event_json(item.raw_text, item.source_url)
            if raw_json:
                try:
                    cleaned = raw_json
                    if "```json" in cleaned:
                        cleaned = cleaned.split("```json")[1].split("```")[0].strip()
                    elif "```" in cleaned:
                        cleaned = cleaned.split("```")[1].split("```")[0].strip()
                    extracted_dict = json.loads(cleaned)
                except Exception:
                    extracted_dict = None

        # 2. Fallback to deterministic regex/pattern parser
        if not extracted_dict:
            extracted_dict = FallbackEventParser.parse(
                raw_text=item.raw_text,
                source_url=item.source_url,
                title=item.title,
            )

        if not extracted_dict or not extracted_dict.get("name"):
            return None

        # 3. Generate canonical slug
        event_id = generate_event_slug(
            extracted_dict["name"],
            extracted_dict.get("start_date"),
        )

        # 4. Construct Pydantic submodels
        loc_data = extracted_dict.get("location") or {}
        location = LocationInfo(
            city=loc_data.get("city"),
            country=loc_data.get("country"),
            venue=loc_data.get("venue"),
            is_virtual=bool(loc_data.get("is_virtual", False)),
        )

        cfp_obj = None
        cfp_data = extracted_dict.get("cfp")
        if cfp_data and isinstance(cfp_data, dict):
            cfp_obj = CFPDetails(
                cfp_url=cfp_data.get("cfp_url"),
                deadline=cfp_data.get("deadline"),
                status=cfp_data.get("status", "OPEN"),
                submission_format=cfp_data.get("submission_format", "Talk abstract"),
            )

        tiers = []
        for t in extracted_dict.get("sponsorship_tiers", []):
            if isinstance(t, dict) and t.get("tier_name"):
                tiers.append(
                    SponsorshipTier(
                        tier_name=t["tier_name"],
                        price_usd=t.get("price_usd"),
                        perks=t.get("perks", []),
                        is_available=t.get("is_available", True),
                    )
                )

        confidence = calculate_confidence(extracted_dict)
        now_utc = datetime.now(timezone.utc).isoformat()

        return ConferenceEvent(
            event_id=event_id,
            name=extracted_dict["name"],
            website_url=extracted_dict.get("website_url") or item.source_url,
            location=location,
            topics=extracted_dict.get("topics", ["AI/ML"]),
            event_type=extracted_dict.get("event_type", "Conference"),
            start_date=extracted_dict.get("start_date"),
            end_date=extracted_dict.get("end_date"),
            cfp=cfp_obj,
            sponsorship_tiers=tiers,
            sponsorship_deadline=extracted_dict.get("sponsorship_deadline"),
            source_url=item.source_url,
            extraction_confidence=confidence,
            last_verified_timestamp=now_utc,
        )
