"""Configuration and Company Profile manager for Conference Events Tracker."""

import os
from pathlib import Path
from typing import Any, Dict, List
import yaml

from src.models.profile import (
    CompanyProfile,
    SpeakerProfile,
    SponsorshipPreferences,
    TalkAbstractProposal,
)

BASE_DIR = Path(__file__).resolve().parent.parent
CONFIG_DIR = BASE_DIR / "config"
DATA_DIR = BASE_DIR / "data"
DEFAULT_PROFILE_PATH = CONFIG_DIR / "company_profile.yaml"
DEFAULT_TRACKER_CONFIG_PATH = CONFIG_DIR / "tracker_config.yaml"
DEFAULT_DB_PATH = DATA_DIR / "events.db"


class Settings:
    """Loads tracker configurations and company knowledge profile."""

    def __init__(
        self,
        profile_path: Path = DEFAULT_PROFILE_PATH,
        config_path: Path = DEFAULT_TRACKER_CONFIG_PATH,
        db_path: Path = DEFAULT_DB_PATH,
    ):
        self.profile_path = Path(profile_path)
        self.config_path = Path(config_path)
        self.db_path = Path(db_path)
        self.claude_key: str = os.getenv("CLAUDE_KEY", "")

        self.tracker_config: Dict[str, Any] = self._load_tracker_config()
        self.company_profile: CompanyProfile = self._load_company_profile()

    def _load_tracker_config(self) -> Dict[str, Any]:
        if not self.config_path.exists():
            return {
                "notifications": {
                    "urgent_threshold_days": 7,
                    "approaching_threshold_days": 30,
                },
                "defaults": {
                    "database_path": str(DEFAULT_DB_PATH),
                    "monitored_topics": ["AI/ML", "Cloud", "Distributed Systems", "Security"],
                },
            }
        with open(self.config_path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}

    def _load_company_profile(self) -> CompanyProfile:
        if not self.profile_path.exists():
            return CompanyProfile(
                name="Default Company",
                legal_name="Default Company Inc.",
                website="https://example.com",
                domain="example.com",
                contact_email="contact@example.com",
                mission="Autonomous technology innovation.",
                industry="Software",
                company_size="10-50",
            )
        with open(self.profile_path, "r", encoding="utf-8") as f:
            raw = yaml.safe_load(f) or {}

        comp_dict = raw.get("company", {})
        speakers_raw = raw.get("speakers", [])
        talks_raw = raw.get("talk_proposals", [])
        sponsor_raw = raw.get("sponsorship", {})

        speakers = [SpeakerProfile(**s) for s in speakers_raw]
        talks = [TalkAbstractProposal(**t) for t in talks_raw]
        sponsorship = SponsorshipPreferences(**sponsor_raw) if sponsor_raw else None

        return CompanyProfile(
            name=comp_dict.get("name", "AIntropy Systems"),
            legal_name=comp_dict.get("legal_name", "AIntropy Systems Inc."),
            website=comp_dict.get("website", "https://aintropy.ai"),
            domain=comp_dict.get("domain", "aintropy.ai"),
            twitter=comp_dict.get("twitter"),
            linkedin=comp_dict.get("linkedin"),
            contact_email=comp_dict.get("contact_email", "events@aintropy.ai"),
            phone=comp_dict.get("phone"),
            address=comp_dict.get("address"),
            mission=comp_dict.get("mission", ""),
            industry=comp_dict.get("industry", "Software"),
            company_size=comp_dict.get("company_size", "50-100"),
            speakers=speakers,
            talk_proposals=talks,
            sponsorship=sponsorship,
        )

    @property
    def urgent_threshold_days(self) -> int:
        return int(self.tracker_config.get("notifications", {}).get("urgent_threshold_days", 7))

    @property
    def approaching_threshold_days(self) -> int:
        return int(self.tracker_config.get("notifications", {}).get("approaching_threshold_days", 30))

    @property
    def monitored_topics(self) -> List[str]:
        return list(self.tracker_config.get("defaults", {}).get("monitored_topics", []))
