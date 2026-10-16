"""Application form submission and Human-in-the-Loop (HITL) models."""

from enum import Enum
from typing import Any, Dict, Optional
from pydantic import BaseModel, Field


class SubmissionStatus(str, Enum):
    DRAFT = "DRAFT"
    PENDING_HUMAN_APPROVAL = "PENDING_HUMAN_APPROVAL"
    APPROVED = "APPROVED"
    SUBMITTED = "SUBMITTED"
    REJECTED = "REJECTED"


class FormType(str, Enum):
    CFP = "CFP"
    SPONSORSHIP = "SPONSORSHIP"


class AutofillFormDraft(BaseModel):
    """Generated application form draft pending human inspection and approval."""
    draft_id: str
    event_id: str
    event_name: str
    form_type: FormType
    fields_mapped: Dict[str, Any]
    speaker_id: Optional[str] = None
    talk_id: Optional[str] = None
    sponsorship_tier: Optional[str] = None
    status: SubmissionStatus = SubmissionStatus.PENDING_HUMAN_APPROVAL
    human_approver: Optional[str] = None
    approved_at: Optional[str] = None
    notes: Optional[str] = None
