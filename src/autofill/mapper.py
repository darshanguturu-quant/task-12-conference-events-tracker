"""Autofill form mapper connecting company knowledge base to conference forms."""

import uuid
from typing import Any, Dict, Optional
from src.models.event import ConferenceEvent
from src.models.profile import CompanyProfile, SpeakerProfile, TalkAbstractProposal
from src.models.submission import AutofillFormDraft, FormType, SubmissionStatus


class FormAutofillMapper:
    """Maps corporate profiles and talk libraries to conference submission forms."""

    def __init__(self, profile: CompanyProfile):
        self.profile = profile

    def build_cfp_draft(
        self,
        event: ConferenceEvent,
        speaker_id: Optional[str] = None,
        talk_id: Optional[str] = None,
    ) -> AutofillFormDraft:
        """Create a structured CFP talk proposal draft."""
        # 1. Resolve Speaker
        speaker = self._resolve_speaker(speaker_id, event)
        # 2. Resolve Talk Abstract
        talk = self._resolve_talk(talk_id, speaker, event)

        fields: Dict[str, Any] = {
            "conference_name": event.name,
            "conference_website": event.website_url,
            "cfp_portal_url": event.cfp.cfp_url if event.cfp else event.website_url,
            "speaker_full_name": speaker.name if speaker else "TBD Speaker",
            "speaker_job_title": speaker.title if speaker else "Technical Specialist",
            "speaker_email": speaker.email if speaker else self.profile.contact_email,
            "speaker_biography": speaker.bio if speaker else self.profile.mission,
            "speaker_github_handle": speaker.github if speaker else "",
            "speaker_twitter_handle": speaker.twitter if speaker else "",
            "speaker_linkedin_url": speaker.linkedin if speaker else "",
            "organization_name": self.profile.name,
            "organization_website": self.profile.website,
            "talk_title": talk.title if talk else f"Technical Innovation at {event.name}",
            "talk_abstract": talk.abstract if talk else f"Presentation on modern engineering practices for {event.name}.",
            "target_audience": talk.audience_level if talk else "Intermediate",
            "session_duration_minutes": talk.duration_minutes if talk else 40,
            "key_takeaways": "\n".join([f"- {t}" for t in talk.key_takeaways]) if talk else "",
        }

        draft_id = f"CFP-{event.event_id}-{uuid.uuid4().hex[:6]}"
        return AutofillFormDraft(
            draft_id=draft_id,
            event_id=event.event_id,
            event_name=event.name,
            form_type=FormType.CFP,
            fields_mapped=fields,
            speaker_id=speaker.id if speaker else None,
            talk_id=talk.id if talk else None,
            status=SubmissionStatus.PENDING_HUMAN_APPROVAL,
            notes="Generated via Company Profile Knowledge Base. Pending human review.",
        )

    def build_sponsorship_draft(
        self,
        event: ConferenceEvent,
        requested_tier: Optional[str] = None,
    ) -> AutofillFormDraft:
        """Create a structured corporate sponsorship application draft."""
        spon_prefs = self.profile.sponsorship
        tier = requested_tier or (spon_prefs.preferred_tiers[0] if (spon_prefs and spon_prefs.preferred_tiers) else "Silver")

        fields: Dict[str, Any] = {
            "conference_name": event.name,
            "conference_website": event.website_url,
            "company_name": self.profile.name,
            "company_legal_name": self.profile.legal_name,
            "company_website": self.profile.website,
            "contact_email": self.profile.contact_email,
            "billing_email": spon_prefs.billing_contact if spon_prefs else self.profile.contact_email,
            "company_phone": self.profile.phone or "",
            "company_address": self.profile.address or "",
            "marketing_tagline": spon_prefs.marketing_tagline if spon_prefs else self.profile.mission,
            "company_logo_url": spon_prefs.logo_url if spon_prefs else "",
            "requested_sponsorship_tier": tier,
        }

        draft_id = f"SPON-{event.event_id}-{uuid.uuid4().hex[:6]}"
        return AutofillFormDraft(
            draft_id=draft_id,
            event_id=event.event_id,
            event_name=event.name,
            form_type=FormType.SPONSORSHIP,
            fields_mapped=fields,
            sponsorship_tier=tier,
            status=SubmissionStatus.PENDING_HUMAN_APPROVAL,
            notes=f"Sponsorship draft for {tier} tier. Requires budget confirmation.",
        )

    def _resolve_speaker(self, speaker_id: Optional[str], event: ConferenceEvent) -> Optional[SpeakerProfile]:
        if speaker_id:
            for s in self.profile.speakers:
                if s.id == speaker_id:
                    return s

        # Match by topic affinity
        for s in self.profile.speakers:
            if any(t.lower() in [x.lower() for x in event.topics] for t in s.expertise_tags):
                return s

        return self.profile.speakers[0] if self.profile.speakers else None

    def _resolve_talk(
        self,
        talk_id: Optional[str],
        speaker: Optional[SpeakerProfile],
        event: ConferenceEvent,
    ) -> Optional[TalkAbstractProposal]:
        if talk_id:
            for t in self.profile.talk_proposals:
                if t.id == talk_id:
                    return t

        # Match by speaker and event topic
        speaker_talks = [t for t in self.profile.talk_proposals if (not speaker or t.speaker_id == speaker.id)]
        for t in speaker_talks:
            if any(top.lower() in t.category.lower() for top in event.topics):
                return t

        return speaker_talks[0] if speaker_talks else (self.profile.talk_proposals[0] if self.profile.talk_proposals else None)
