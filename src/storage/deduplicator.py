"""Deduplication and entity merging for cross-source event records."""

import re
from typing import Optional
from urllib.parse import urlparse
from src.models.event import ConferenceEvent


def extract_domain(url: str) -> str:
    """Extract registered domain name from URL."""
    if not url or url.startswith("file:"):
        return ""
    try:
        netloc = urlparse(url).netloc.lower()
        # Strip subdomains like www.
        netloc = re.sub(r"^www\.", "", netloc)
        return netloc
    except Exception:
        return ""


class EventDeduplicator:
    """Identifies duplicate event listings and merges complementary metadata."""

    @staticmethod
    def is_same_event(incoming: ConferenceEvent, existing: ConferenceEvent) -> bool:
        """Evaluate if two event representations refer to the same physical conference."""
        if incoming.event_id == existing.event_id:
            return True

        # Check domain match + start year match
        in_domain = extract_domain(incoming.website_url)
        ex_domain = extract_domain(existing.website_url)
        if in_domain and ex_domain and in_domain == ex_domain:
            in_year = incoming.start_date[:4] if incoming.start_date else ""
            ex_year = existing.start_date[:4] if existing.start_date else ""
            if in_year and ex_year and in_year == ex_year:
                return True

        return False

    @classmethod
    def merge_events(cls, incoming: ConferenceEvent, existing: ConferenceEvent) -> ConferenceEvent:
        """Merge incoming event attributes into existing record non-destructively."""
        # Prefer higher confidence for primary strings
        prefer_incoming = incoming.extraction_confidence > existing.extraction_confidence

        name = incoming.name if prefer_incoming else existing.name
        website = incoming.website_url if prefer_incoming else existing.website_url
        start_date = incoming.start_date or existing.start_date
        end_date = incoming.end_date or existing.end_date

        # Merge locations
        loc = existing.location
        if incoming.location.city and not loc.city:
            loc.city = incoming.location.city
        if incoming.location.country and not loc.country:
            loc.country = incoming.location.country
        if incoming.location.venue and not loc.venue:
            loc.venue = incoming.location.venue
        loc.is_virtual = loc.is_virtual or incoming.location.is_virtual

        # Merge topics
        merged_topics = sorted(list(set(existing.topics + incoming.topics)))

        # Merge CFP details
        cfp = existing.cfp
        if incoming.cfp:
            if not cfp:
                cfp = incoming.cfp
            else:
                if incoming.cfp.deadline and not cfp.deadline:
                    cfp.deadline = incoming.cfp.deadline
                if incoming.cfp.cfp_url and not cfp.cfp_url:
                    cfp.cfp_url = incoming.cfp.cfp_url

        # Merge sponsorship tiers
        tier_map = {t.tier_name.lower(): t for t in existing.sponsorship_tiers}
        for t in incoming.sponsorship_tiers:
            if t.tier_name.lower() not in tier_map:
                tier_map[t.tier_name.lower()] = t
        merged_tiers = list(tier_map.values())

        return ConferenceEvent(
            event_id=existing.event_id,
            name=name,
            website_url=website,
            location=loc,
            topics=merged_topics,
            event_type=existing.event_type or incoming.event_type,
            start_date=start_date,
            end_date=end_date,
            cfp=cfp,
            sponsorship_tiers=merged_tiers,
            sponsorship_deadline=existing.sponsorship_deadline or incoming.sponsorship_deadline,
            source_url=incoming.source_url,
            extraction_confidence=max(incoming.extraction_confidence, existing.extraction_confidence),
            last_verified_timestamp=incoming.last_verified_timestamp,
        )
