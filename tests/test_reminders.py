"""Tests for deadline countdown math and urgency classification."""

from datetime import datetime, timezone
from src.models.event import CFPDetails, ConferenceEvent, LocationInfo
from src.reminders.notifier import DeadlineNotifier


def test_deadline_notifier_urgency():
    as_of = datetime(2026, 10, 15, tzinfo=timezone.utc)
    notifier = DeadlineNotifier(urgent_threshold_days=7, approaching_threshold_days=30)

    events = [
        # CFP closing in 3 days -> URGENT
        ConferenceEvent(
            event_id="e-urgent",
            name="Urgent CFP Conf",
            website_url="http://u.com",
            location=LocationInfo(),
            start_date="2026-12-01",
            cfp=CFPDetails(cfp_url="http://u.com/cfp", deadline="2026-10-18", status="OPEN"),
            source_url="http://u.com",
            last_verified_timestamp="2026-10-15T00:00:00Z",
        ),
        # CFP closing in 20 days -> APPROACHING
        ConferenceEvent(
            event_id="e-approaching",
            name="Approaching CFP Conf",
            website_url="http://a.com",
            location=LocationInfo(),
            start_date="2026-12-01",
            cfp=CFPDetails(cfp_url="http://a.com/cfp", deadline="2026-11-04", status="OPEN"),
            source_url="http://a.com",
            last_verified_timestamp="2026-10-15T00:00:00Z",
        ),
        # CFP closing in 50 days -> ACTIVE
        ConferenceEvent(
            event_id="e-active",
            name="Active CFP Conf",
            website_url="http://act.com",
            location=LocationInfo(),
            start_date="2027-01-15",
            cfp=CFPDetails(cfp_url="http://act.com/cfp", deadline="2026-12-04", status="OPEN"),
            source_url="http://act.com",
            last_verified_timestamp="2026-10-15T00:00:00Z",
        ),
    ]

    rems = notifier.evaluate_reminders(events, as_of_date=as_of)

    cfp_rems = [r for r in rems if r.deadline_type == "CFP"]
    assert len(cfp_rems) == 3

    assert cfp_rems[0].event_name == "Urgent CFP Conf"
    assert cfp_rems[0].urgency == "URGENT"
    assert cfp_rems[0].days_remaining == 3

    assert cfp_rems[1].event_name == "Approaching CFP Conf"
    assert cfp_rems[1].urgency == "APPROACHING"
    assert cfp_rems[1].days_remaining == 20

    assert cfp_rems[2].event_name == "Active CFP Conf"
    assert cfp_rems[2].urgency == "ACTIVE"
    assert cfp_rems[2].days_remaining == 50
