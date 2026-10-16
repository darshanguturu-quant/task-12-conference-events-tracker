"""Conference event data models and extraction schemas."""

from typing import List, Optional
from pydantic import BaseModel, Field


class LocationInfo(BaseModel):
    """Conference physical or virtual location."""
    city: Optional[str] = None
    country: Optional[str] = None
    venue: Optional[str] = None
    is_virtual: bool = False

    @property
    def display_location(self) -> str:
        if self.is_virtual and not self.city:
            return "Virtual / Online"
        locs = [p for p in [self.city, self.country] if p]
        base = ", ".join(locs) if locs else "Location TBD"
        return f"{base} (Virtual Option)" if self.is_virtual else base


class CFPDetails(BaseModel):
    """Call for Papers (CFP) submission requirements and deadlines."""
    cfp_url: Optional[str] = None
    deadline: Optional[str] = Field(None, description="ISO Date string YYYY-MM-DD or YYYY-MM-DDTHH:MM:SS")
    status: str = Field(default="OPEN", description="OPEN, CLOSED, or UNANNOUNCED")
    submission_format: Optional[str] = "Talk abstract (300-500 words)"


class SponsorshipTier(BaseModel):
    """Conference sponsorship package tier."""
    tier_name: str
    price_usd: Optional[float] = None
    perks: List[str] = []
    is_available: bool = True


class ConferenceEvent(BaseModel):
    """Structured and validated conference entity."""
    event_id: str = Field(..., description="Canonical unique slug e.g. pycon-us-2025")
    name: str = Field(..., description="Conference official name")
    website_url: str = Field(..., description="Official conference website")
    location: LocationInfo = Field(default_factory=LocationInfo)
    topics: List[str] = Field(default_factory=list, description="Primary technical topic tags")
    event_type: str = Field(default="Conference")
    start_date: Optional[str] = Field(None, description="Event start date YYYY-MM-DD")
    end_date: Optional[str] = Field(None, description="Event end date YYYY-MM-DD")
    cfp: Optional[CFPDetails] = None
    sponsorship_tiers: List[SponsorshipTier] = Field(default_factory=list)
    sponsorship_deadline: Optional[str] = None
    source_url: str = Field(..., description="Verifiable provenance URL where data was extracted")
    extraction_confidence: float = Field(default=1.0, ge=0.0, le=1.0, description="Confidence score 0.0 to 1.0")
    last_verified_timestamp: str = Field(..., description="ISO timestamp of last verification")
