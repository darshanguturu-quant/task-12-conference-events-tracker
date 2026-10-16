"""Human-in-the-Loop (HITL) submission gate enforcing affirmative human authorization."""

from typing import Optional, Tuple
from src.models.submission import AutofillFormDraft, SubmissionStatus
from src.storage.repository import EventRepository


class HumanInTheLoopGate:
    """Enforces human sign-off boundaries before dispatching any application or sponsorship."""

    @staticmethod
    def approve_and_submit(
        draft_id: str,
        approver_identity: str,
        repo: EventRepository,
        notes: Optional[str] = None,
    ) -> Tuple[bool, str, Optional[AutofillFormDraft]]:
        """Affirmatively approve and submit a pending application draft."""
        draft = repo.get_draft(draft_id)
        if not draft:
            return False, f"Draft '{draft_id}' not found in database.", None

        if draft.status == SubmissionStatus.SUBMITTED:
            return False, f"Draft '{draft_id}' has already been submitted on {draft.approved_at}.", draft

        if draft.status == SubmissionStatus.REJECTED:
            return False, f"Draft '{draft_id}' was rejected and cannot be submitted.", draft

        # Transition to SUBMITTED
        success = repo.update_draft_status(
            draft_id=draft_id,
            status=SubmissionStatus.SUBMITTED,
            approver=approver_identity,
            notes=notes or f"Approved and released by {approver_identity}.",
        )

        if not success:
            return False, "Failed to update draft status in database.", None

        updated = repo.get_draft(draft_id)
        return True, f"Submission '{draft_id}' successfully authorized and released.", updated

    @staticmethod
    def reject_draft(
        draft_id: str,
        reviewer_identity: str,
        repo: EventRepository,
        reason: str,
    ) -> Tuple[bool, str]:
        """Formally reject a pending draft."""
        draft = repo.get_draft(draft_id)
        if not draft:
            return False, f"Draft '{draft_id}' not found."

        success = repo.update_draft_status(
            draft_id=draft_id,
            status=SubmissionStatus.REJECTED,
            approver=reviewer_identity,
            notes=f"Rejected by {reviewer_identity}: {reason}",
        )
        return success, f"Draft '{draft_id}' marked as REJECTED."
