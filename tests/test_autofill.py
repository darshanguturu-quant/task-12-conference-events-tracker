"""Tests for application form autofill mapping and Human-in-the-Loop submission gate."""

from src.autofill.hitl_gate import HumanInTheLoopGate
from src.autofill.mapper import FormAutofillMapper
from src.models.event import ConferenceEvent
from src.models.profile import CompanyProfile
from src.models.submission import FormType, SubmissionStatus
from src.storage.repository import EventRepository


def test_autofill_cfp_mapping(mock_profile: CompanyProfile, mock_event: ConferenceEvent):
    mapper = FormAutofillMapper(mock_profile)
    draft = mapper.build_cfp_draft(mock_event)

    assert draft.form_type == FormType.CFP
    assert draft.status == SubmissionStatus.PENDING_HUMAN_APPROVAL
    assert draft.fields_mapped["speaker_full_name"] == "Jane Doe"
    assert draft.fields_mapped["speaker_email"] == "jane@testcorp.io"
    assert draft.fields_mapped["talk_title"] == "Building Resilient Multi-Agent Mesh"
    assert draft.fields_mapped["organization_name"] == "Test Corp"


def test_autofill_sponsorship_mapping(mock_profile: CompanyProfile, mock_event: ConferenceEvent):
    mapper = FormAutofillMapper(mock_profile)
    draft = mapper.build_sponsorship_draft(mock_event, requested_tier="Platinum")

    assert draft.form_type == FormType.SPONSORSHIP
    assert draft.status == SubmissionStatus.PENDING_HUMAN_APPROVAL
    assert draft.fields_mapped["requested_sponsorship_tier"] == "Platinum"
    assert draft.fields_mapped["company_name"] == "Test Corp"


def test_hitl_gate_enforcement(temp_db: EventRepository, mock_profile: CompanyProfile, mock_event: ConferenceEvent):
    temp_db.upsert_event(mock_event)
    mapper = FormAutofillMapper(mock_profile)
    draft = mapper.build_cfp_draft(mock_event)
    temp_db.save_draft(draft)

    # 1. Verify initial status
    initial_draft = temp_db.get_draft(draft.draft_id)
    assert initial_draft.status == SubmissionStatus.PENDING_HUMAN_APPROVAL

    # 2. Authorize submission via Human-in-the-Loop gate
    success, msg, submitted = HumanInTheLoopGate.approve_and_submit(
        draft_id=draft.draft_id,
        approver_identity="Jane Doe",
        repo=temp_db,
    )
    assert success
    assert submitted.status == SubmissionStatus.SUBMITTED
    assert submitted.human_approver == "Jane Doe"
    assert submitted.approved_at is not None

    # 3. Repeat submission should be rejected
    resubmit_success, err_msg, _ = HumanInTheLoopGate.approve_and_submit(
        draft_id=draft.draft_id,
        approver_identity="Jane Doe",
        repo=temp_db,
    )
    assert not resubmit_success
    assert "already been submitted" in err_msg


def test_hitl_gate_rejection(temp_db: EventRepository, mock_profile: CompanyProfile, mock_event: ConferenceEvent):
    temp_db.upsert_event(mock_event)
    mapper = FormAutofillMapper(mock_profile)
    draft = mapper.build_cfp_draft(mock_event)
    temp_db.save_draft(draft)

    success, msg = HumanInTheLoopGate.reject_draft(
        draft_id=draft.draft_id,
        reviewer_identity="CTO Reviewer",
        repo=temp_db,
        reason="Talk abstract needs revision.",
    )
    assert success
    reloaded = temp_db.get_draft(draft.draft_id)
    assert reloaded.status == SubmissionStatus.REJECTED
