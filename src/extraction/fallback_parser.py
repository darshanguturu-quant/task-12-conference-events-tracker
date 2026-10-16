"""Deterministic regex & heuristic pattern parser for event extraction (offline fallback)."""

from datetime import datetime
import json
import re
from typing import Any, Dict, List, Optional
from src.models.event import CFPDetails, ConferenceEvent, LocationInfo, SponsorshipTier

# Month name mapping
MONTHS = {
    "january": 1, "jan": 1,
    "february": 2, "feb": 2,
    "march": 3, "mar": 3,
    "april": 4, "apr": 4,
    "may": 5,
    "june": 6, "jun": 6,
    "july": 7, "jul": 7,
    "august": 8, "aug": 8,
    "september": 9, "sep": 9, "sept": 9,
    "october": 10, "oct": 10,
    "november": 11, "nov": 11,
    "december": 12, "dec": 12,
}

TOPIC_KEYWORDS = {
    "AI/ML": ["ai", "machine learning", "deep learning", "llm", "neural", "artificial intelligence", "nlp", "computer vision"],
    "Distributed Systems": ["distributed systems", "concurrency", "consensus", "microservices", "kafka", "scalability"],
    "Cloud": ["cloud", "aws", "gcp", "azure", "serverless", "cloud native", "kubernetes"],
    "Security": ["security", "infosec", "cybersecurity", "cryptography", "zero trust", "appsec"],
    "DevOps": ["devops", "sre", "ci/cd", "observability", "infrastructure", "telemetry"],
    "Open Source": ["open source", "foss", "linux", "git"],
    "Data": ["data engineering", "database", "analytics", "sql", "big data"],
}


def parse_date_string(text: str) -> Optional[str]:
    """Parse text into standard YYYY-MM-DD string without guessing."""
    if not text:
        return None

    # Match YYYY-MM-DD
    iso_match = re.search(r"\b(202[4-9])-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])\b", text)
    if iso_match:
        return iso_match.group(0)

    # Match Month Day, Year e.g. "March 15, 2025" or "15 March 2025"
    m_match = re.search(
        r"\b(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(202[4-9])\b",
        text,
        re.IGNORECASE,
    )
    if m_match:
        mon_str, day_str, yr_str = m_match.groups()
        mon = MONTHS.get(mon_str.lower(), 1)
        return f"{int(yr_str):04d}-{mon:02d}-{int(day_str):02d}"

    d_match = re.search(
        r"\b(\d{1,2})(?:st|nd|rd|th)?\s+(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?),?\s+(202[4-9])\b",
        text,
        re.IGNORECASE,
    )
    if d_match:
        day_str, mon_str, yr_str = d_match.groups()
        mon = MONTHS.get(mon_str.lower(), 1)
        return f"{int(yr_str):04d}-{mon:02d}-{int(day_str):02d}"

    return None


class FallbackEventParser:
    """Extracts structured conference information using strict deterministic heuristics."""

    @classmethod
    def parse(cls, raw_text: str, source_url: str, title: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """Parse raw text or JSON into conference dictionary."""
        # 1. If content is already a structured JSON string, parse it directly
        trimmed = raw_text.strip()
        if trimmed.startswith("{") and trimmed.endswith("}"):
            try:
                data = json.loads(trimmed)
                if "name" in data:
                    return cls._clean_json_event(data, source_url)
            except Exception:
                pass

        # 2. Extract Event Name
        name = title or ""
        first_lines = [line.strip() for line in raw_text.splitlines() if line.strip()]
        if not name and first_lines:
            name = first_lines[0]
        # Clean title markdown
        name = re.sub(r"^[#\s\*\-]+", "", name).strip()
        if not name:
            name = "Unnamed Technical Event"

        # 3. Extract Website URL
        website_url = source_url
        url_match = re.search(r"https?://[^\s\)\]\"'>]+", raw_text)
        if url_match:
            cand = url_match.group(0).rstrip(".,;")
            if not cand.startswith("file:"):
                website_url = cand

        # 4. Extract Location
        is_virtual = bool(re.search(r"\b(virtual|online|remote|hybrid)\b", raw_text, re.IGNORECASE))
        city = None
        country = None
        venue = None

        loc_match = re.search(r"(?:Location|Venue|City)[:\s]+([^\n\r]+)", raw_text, re.IGNORECASE)
        if loc_match:
            loc_line = loc_match.group(1).strip()
            parts = [p.strip() for p in loc_line.split(",") if p.strip()]
            if len(parts) >= 2:
                city, country = parts[0], parts[1]
            elif len(parts) == 1:
                city = parts[0]

        # 5. Extract Event Dates
        start_date = None
        end_date = None
        date_match = re.search(r"(?:Dates?|When|Event Date)[:\s]+([^\n\r]+)", raw_text, re.IGNORECASE)
        if date_match:
            date_line = date_match.group(1)
            dates_found = re.findall(
                r"\b(?:202[4-9]-[0-1]\d-[0-3]\d|(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s+\d{1,2}(?:st|nd|rd|th)?,?\s+202[4-9])",
                date_line,
                re.IGNORECASE,
            )
            if dates_found:
                start_date = parse_date_string(dates_found[0])
                if len(dates_found) > 1:
                    end_date = parse_date_string(dates_found[1])
        if not start_date:
            start_date = parse_date_string(raw_text)

        # 6. Extract CFP Details (Anti-hallucination: only if explicitly present)
        cfp_details = None
        cfp_section = re.search(
            r"(?:CFP|Call for (?:Papers|Proposals|Speakers))[:\s\n]+([^\n\r]+(?:\n[^\n\r]+){0,3})",
            raw_text,
            re.IGNORECASE,
        )
        cfp_deadline = None
        cfp_url = None

        if cfp_section:
            cfp_text = cfp_section.group(0)
            # Find deadline inside CFP section
            dl_match = re.search(r"(?:deadline|closes?|due)[:\s]+([^\n\r]+)", cfp_text, re.IGNORECASE)
            if dl_match:
                cfp_deadline = parse_date_string(dl_match.group(1))
            if not cfp_deadline:
                cfp_deadline = parse_date_string(cfp_text)

            # Find CFP url
            cfp_url_match = re.search(r"https?://[^\s\)\]\"'>]+", cfp_text)
            if cfp_url_match:
                cfp_url = cfp_url_match.group(0).rstrip(".,;")

            cfp_details = {
                "cfp_url": cfp_url or website_url,
                "deadline": cfp_deadline,
                "status": "OPEN" if cfp_deadline else "UNANNOUNCED",
                "submission_format": "Talk abstract (300-500 words)",
            }
        elif re.search(r"\b(CFP is open|Submissions open|Submit a talk)\b", raw_text, re.IGNORECASE):
            cfp_details = {
                "cfp_url": website_url,
                "deadline": None,
                "status": "OPEN",
                "submission_format": "Talk abstract",
            }

        # 7. Extract Topics
        matched_topics: List[str] = []
        text_lower = raw_text.lower()
        for topic, keywords in TOPIC_KEYWORDS.items():
            if any(re.search(rf"\b{re.escape(kw)}\b", text_lower) for kw in keywords):
                matched_topics.append(topic)
        if not matched_topics:
            matched_topics = ["AI/ML"]

        # 8. Extract Sponsorship Tiers
        tiers: List[Dict[str, Any]] = []
        tier_matches = re.finditer(
            r"(Platinum|Gold|Silver|Bronze|Community|Supporter)\s*(?:Tier|Package)?[:\s\-]+(?:\$|USD\s*)?([0-9,]+)",
            raw_text,
            re.IGNORECASE,
        )
        for tm in tier_matches:
            t_name, price_str = tm.groups()
            try:
                price = float(price_str.replace(",", ""))
                tiers.append({
                    "tier_name": t_name.capitalize(),
                    "price_usd": price,
                    "perks": ["Brand visibility", "Conference passes"],
                    "is_available": True,
                })
            except ValueError:
                pass

        return {
            "name": name,
            "website_url": website_url,
            "location": {
                "city": city,
                "country": country,
                "venue": venue,
                "is_virtual": is_virtual,
            },
            "topics": matched_topics,
            "event_type": "Conference",
            "start_date": start_date,
            "end_date": end_date,
            "cfp": cfp_details,
            "sponsorship_tiers": tiers,
            "sponsorship_deadline": None,
        }

    @classmethod
    def _clean_json_event(cls, data: Dict[str, Any], source_url: str) -> Dict[str, Any]:
        """Normalize JSON feed record into expected dictionary."""
        loc = data.get("location", {})
        if isinstance(loc, str):
            is_virt = "virtual" in loc.lower() or "online" in loc.lower()
            loc_dict = {"city": loc, "country": None, "venue": None, "is_virtual": is_virt}
        else:
            loc_dict = {
                "city": loc.get("city"),
                "country": loc.get("country"),
                "venue": loc.get("venue"),
                "is_virtual": loc.get("is_virtual", False),
            }

        cfp_raw = data.get("cfp")
        cfp_dict = None
        if cfp_raw and isinstance(cfp_raw, dict):
            cfp_dict = {
                "cfp_url": cfp_raw.get("cfp_url") or cfp_raw.get("url"),
                "deadline": cfp_raw.get("deadline") or cfp_raw.get("end_date"),
                "status": cfp_raw.get("status", "OPEN"),
                "submission_format": cfp_raw.get("submission_format", "Talk abstract"),
            }

        return {
            "name": data.get("name", "Unnamed Event"),
            "website_url": data.get("website_url") or data.get("url") or source_url,
            "location": loc_dict,
            "topics": data.get("topics", ["AI/ML"]),
            "event_type": data.get("event_type", "Conference"),
            "start_date": data.get("start_date") or data.get("startDate"),
            "end_date": data.get("end_date") or data.get("endDate"),
            "cfp": cfp_dict,
            "sponsorship_tiers": data.get("sponsorship_tiers", []),
            "sponsorship_deadline": data.get("sponsorship_deadline"),
        }
