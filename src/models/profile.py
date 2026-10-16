"""Company and speaker profile models for autofill assistance."""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class SpeakerProfile(BaseModel):
    """Company speaker roster member."""
    id: str
    name: str
    title: str
    email: str
    bio: str
    github: Optional[str] = None
    twitter: Optional[str] = None
    linkedin: Optional[str] = None
    expertise_tags: List[str] = Field(default_factory=list)


class TalkAbstractProposal(BaseModel):
    """Pre-approved technical talk proposal."""
    id: str
    title: str
    speaker_id: str
    category: str
    abstract: str
    audience_level: str = "Intermediate"
    duration_minutes: int = 40
    key_takeaways: List[str] = Field(default_factory=list)


class SponsorshipPreferences(BaseModel):
    """Company sponsorship defaults."""
    billing_contact: str
    preferred_tiers: List[str] = Field(default_factory=list)
    target_audience: List[str] = Field(default_factory=list)
    marketing_tagline: str
    logo_url: Optional[str] = None


class CompanyProfile(BaseModel):
    """Complete corporate knowledge base."""
    name: str
    legal_name: str
    website: str
    domain: str
    twitter: Optional[str] = None
    linkedin: Optional[str] = None
    contact_email: str
    phone: Optional[str] = None
    address: Optional[str] = None
    mission: str
    industry: str
    company_size: str
    speakers: List[SpeakerProfile] = Field(default_factory=list)
    talk_proposals: List[TalkAbstractProposal] = Field(default_factory=list)
    sponsorship: Optional[SponsorshipPreferences] = None
