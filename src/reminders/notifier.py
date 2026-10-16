"""Deadline evaluation and proactive reminder engine for conferences and CFPs."""

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import List, Optional

from src.models.event import ConferenceEvent


@dataclass
class DeadlineReminder:
    """Instantiated reminder for an approaching deadline."""
    event_id: str
    event_name: str
    deadline_type: str  # 'CFP' or 'EVENT_START' or 'SPONSORSHIP'
    deadline_date: str
    days_remaining: int
    urgency: str       # 'URGENT', 'APPROACHING', 'ACTIVE', 'EXPIRED'
    action_url: str
    message: str


class DeadlineNotifier:
    """Evaluates time horizons and compiles prioritized alerts for technical teams."""

    def __init__(self, urgent_threshold_days: int = 7, approaching_threshold_days: int = 30):
        self.urgent_days = urgent_threshold_days
        self.approaching_days = approaching_threshold_days

    def evaluate_reminders(
        self,
        events: List[ConferenceEvent],
        as_of_date: Optional[datetime] = None,
    ) -> List[DeadlineReminder]:
        """Compute countdowns and classify urgency for all open deadlines."""
        today = (as_of_date or datetime.now(timezone.utc)).date()
        reminders: List[DeadlineReminder] = []

        for ev in events:
            # 1. Evaluate CFP Deadline
            if ev.cfp and ev.cfp.deadline and ev.cfp.status == "OPEN":
                try:
                    dl_date = datetime.fromisoformat(ev.cfp.deadline[:10]).date()
                    days = (dl_date - today).days

                    if days >= 0:
                        urgency = self._classify_urgency(days)
                        reminders.append(
                            DeadlineReminder(
                                event_id=ev.event_id,
                                event_name=ev.name,
                                deadline_type="CFP",
                                deadline_date=str(dl_date),
                                days_remaining=days,
                                urgency=urgency,
                                action_url=ev.cfp.cfp_url or ev.website_url,
                                message=(
                                    f"CFP for '{ev.name}' closes in {days} day(s) on {dl_date}. "
                                    f"Prepare speaker abstract submission."
                                ),
                            )
                        )
                except Exception:
                    pass

            # 2. Evaluate Sponsorship Deadline
            if ev.sponsorship_deadline:
                try:
                    sp_date = datetime.fromisoformat(ev.sponsorship_deadline[:10]).date()
                    sp_days = (sp_date - today).days

                    if sp_days >= 0:
                        urgency = self._classify_urgency(sp_days)
                        reminders.append(
                            DeadlineReminder(
                                event_id=ev.event_id,
                                event_name=ev.name,
                                deadline_type="SPONSORSHIP",
                                deadline_date=str(sp_date),
                                days_remaining=sp_days,
                                urgency=urgency,
                                action_url=ev.website_url,
                                message=f"Sponsorship packages for '{ev.name}' close in {sp_days} day(s) on {sp_date}.",
                            )
                        )
                except Exception:
                    pass

            # 3. Evaluate Conference Start
            if ev.start_date:
                try:
                    start_d = datetime.fromisoformat(ev.start_date[:10]).date()
                    st_days = (start_d - today).days

                    if 0 <= st_days <= self.approaching_days:
                        urgency = self._classify_urgency(st_days)
                        reminders.append(
                            DeadlineReminder(
                                event_id=ev.event_id,
                                event_name=ev.name,
                                deadline_type="EVENT_START",
                                deadline_date=str(start_d),
                                days_remaining=st_days,
                                urgency=urgency,
                                action_url=ev.website_url,
                                message=f"Conference '{ev.name}' starts in {st_days} day(s) on {start_d} ({ev.location.display_location}).",
                            )
                        )
                except Exception:
                    pass

        # Sort reminders by urgency: days_remaining ascending
        reminders.sort(key=lambda r: (0 if r.urgency == "URGENT" else (1 if r.urgency == "APPROACHING" else 2), r.days_remaining))
        return reminders

    def _classify_urgency(self, days: int) -> str:
        if days <= self.urgent_days:
            return "URGENT"
        if days <= self.approaching_days:
            return "APPROACHING"
        return "ACTIVE"
