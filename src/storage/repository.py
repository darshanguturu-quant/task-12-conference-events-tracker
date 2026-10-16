"""SQLite repository for conference events, deduplication, and submission drafts."""

from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
from typing import Any, Dict, List, Optional, Tuple

from src.models.event import CFPDetails, ConferenceEvent, LocationInfo, SponsorshipTier
from src.models.submission import AutofillFormDraft, FormType, SubmissionStatus
from src.storage.database import DatabaseManager
from src.storage.deduplicator import EventDeduplicator


class EventRepository:
    """Provides persistence and querying for conference entities."""

    def __init__(self, db_manager: DatabaseManager):
        self.db = db_manager

    def upsert_event(self, incoming: ConferenceEvent) -> Tuple[bool, ConferenceEvent]:
        """
        Save or merge incoming event.
        Returns (is_new, saved_event).
        """
        existing = self.find_duplicate(incoming)
        if existing:
            merged = EventDeduplicator.merge_events(incoming, existing)
            self._update_event(merged)
            return False, merged
        else:
            self._insert_event(incoming)
            return True, incoming

    def find_duplicate(self, event: ConferenceEvent) -> Optional[ConferenceEvent]:
        """Check if identical or matching event already exists in SQLite."""
        # 1. Exact ID check
        by_id = self.get_event(event.event_id)
        if by_id:
            return by_id

        # 2. Check all events for domain & year match
        all_events = self.list_events()
        for cand in all_events:
            if EventDeduplicator.is_same_event(event, cand):
                return cand

        return None

    def get_event(self, event_id: str) -> Optional[ConferenceEvent]:
        """Retrieve single conference by canonical ID."""
        with self.db.get_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT * FROM events WHERE event_id = ?", (event_id,))
            row = cur.fetchone()
            if not row:
                return None
            return self._row_to_event(row, conn)

    def list_events(
        self,
        topic: Optional[str] = None,
        location: Optional[str] = None,
        is_virtual: Optional[bool] = None,
        cfp_open_only: bool = False,
        within_days: Optional[int] = None,
    ) -> List[ConferenceEvent]:
        """Query conferences with multi-dimensional filtering."""
        with self.db.get_connection() as conn:
            cur = conn.cursor()
            query = "SELECT * FROM events WHERE 1=1"
            params: List[Any] = []

            if is_virtual is not None:
                query += " AND is_virtual = ?"
                params.append(1 if is_virtual else 0)

            if location:
                query += " AND (city LIKE ? OR country LIKE ? OR venue LIKE ?)"
                loc_pattern = f"%{location}%"
                params.extend([loc_pattern, loc_pattern, loc_pattern])

            query += " ORDER BY start_date ASC, name ASC"
            cur.execute(query, params)
            rows = cur.fetchall()

            events = [self._row_to_event(r, conn) for r in rows]

            # In-memory post-filters for JSON lists and deadline dates
            filtered: List[ConferenceEvent] = []
            now_date = datetime.now(timezone.utc).date()

            for ev in events:
                # Topic filter
                if topic:
                    if not any(topic.lower() in t.lower() for t in ev.topics):
                        continue

                # CFP Open filter
                if cfp_open_only:
                    if not ev.cfp or ev.cfp.status != "OPEN":
                        continue
                    if ev.cfp.deadline:
                        try:
                            dl = datetime.fromisoformat(ev.cfp.deadline).date()
                            if dl < now_date:
                                continue  # Already expired
                        except Exception:
                            pass

                # Within Days filter (against start_date or cfp deadline)
                if within_days is not None and within_days > 0:
                    target_date_str = (ev.cfp.deadline if ev.cfp and ev.cfp.deadline else ev.start_date)
                    if not target_date_str:
                        continue
                    try:
                        td = datetime.fromisoformat(target_date_str[:10]).date()
                        days_left = (td - now_date).days
                        if days_left < 0 or days_left > within_days:
                            continue
                    except Exception:
                        continue

                filtered.append(ev)

            return filtered

    def _insert_event(self, event: ConferenceEvent) -> None:
        """Insert brand new event into SQLite."""
        with self.db.get_connection() as conn:
            cur = conn.cursor()
            cur.execute(
                """
                INSERT INTO events (
                    event_id, name, website_url, city, country, venue,
                    is_virtual, topics_json, event_type, start_date, end_date,
                    sponsorship_deadline, source_url, extraction_confidence,
                    last_verified_timestamp
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    event.event_id,
                    event.name,
                    event.website_url,
                    event.location.city,
                    event.location.country,
                    event.location.venue,
                    1 if event.location.is_virtual else 0,
                    json.dumps(event.topics),
                    event.event_type,
                    event.start_date,
                    event.end_date,
                    event.sponsorship_deadline,
                    event.source_url,
                    event.extraction_confidence,
                    event.last_verified_timestamp,
                ),
            )

            # Insert CFP
            if event.cfp:
                cur.execute(
                    """
                    INSERT OR REPLACE INTO cfp_records (
                        event_id, cfp_url, deadline, status, submission_format
                    ) VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        event.event_id,
                        event.cfp.cfp_url,
                        event.cfp.deadline,
                        event.cfp.status,
                        event.cfp.submission_format,
                    ),
                )

            # Insert Sponsorship Tiers
            for t in event.sponsorship_tiers:
                cur.execute(
                    """
                    INSERT INTO sponsorship_tiers (
                        event_id, tier_name, price_usd, perks_json, is_available
                    ) VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        event.event_id,
                        t.tier_name,
                        t.price_usd,
                        json.dumps(t.perks),
                        1 if t.is_available else 0,
                    ),
                )

            conn.commit()

    def _update_event(self, event: ConferenceEvent) -> None:
        """Update existing event record and associated details."""
        with self.db.get_connection() as conn:
            cur = conn.cursor()
            cur.execute(
                """
                UPDATE events SET
                    name = ?, website_url = ?, city = ?, country = ?, venue = ?,
                    is_virtual = ?, topics_json = ?, event_type = ?, start_date = ?,
                    end_date = ?, sponsorship_deadline = ?, source_url = ?,
                    extraction_confidence = ?, last_verified_timestamp = ?
                WHERE event_id = ?
                """,
                (
                    event.name,
                    event.website_url,
                    event.location.city,
                    event.location.country,
                    event.location.venue,
                    1 if event.location.is_virtual else 0,
                    json.dumps(event.topics),
                    event.event_type,
                    event.start_date,
                    event.end_date,
                    event.sponsorship_deadline,
                    event.source_url,
                    event.extraction_confidence,
                    event.last_verified_timestamp,
                    event.event_id,
                ),
            )

            if event.cfp:
                cur.execute(
                    """
                    INSERT OR REPLACE INTO cfp_records (
                        event_id, cfp_url, deadline, status, submission_format
                    ) VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        event.event_id,
                        event.cfp.cfp_url,
                        event.cfp.deadline,
                        event.cfp.status,
                        event.cfp.submission_format,
                    ),
                )

            # Replace sponsorship tiers
            cur.execute("DELETE FROM sponsorship_tiers WHERE event_id = ?", (event.event_id,))
            for t in event.sponsorship_tiers:
                cur.execute(
                    """
                    INSERT INTO sponsorship_tiers (
                        event_id, tier_name, price_usd, perks_json, is_available
                    ) VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        event.event_id,
                        t.tier_name,
                        t.price_usd,
                        json.dumps(t.perks),
                        1 if t.is_available else 0,
                    ),
                )

            conn.commit()

    def _row_to_event(self, row: sqlite3.Row, conn: sqlite3.Connection) -> ConferenceEvent:
        """Convert SQLite row to ConferenceEvent model."""
        event_id = row["event_id"]
        topics = json.loads(row["topics_json"] or "[]")

        loc = LocationInfo(
            city=row["city"],
            country=row["country"],
            venue=row["venue"],
            is_virtual=bool(row["is_virtual"]),
        )

        # Fetch CFP
        cur = conn.cursor()
        cur.execute("SELECT * FROM cfp_records WHERE event_id = ?", (event_id,))
        cfp_row = cur.fetchone()
        cfp_obj = None
        if cfp_row:
            cfp_obj = CFPDetails(
                cfp_url=cfp_row["cfp_url"],
                deadline=cfp_row["deadline"],
                status=cfp_row["status"],
                submission_format=cfp_row["submission_format"],
            )

        # Fetch Sponsorship Tiers
        cur.execute("SELECT * FROM sponsorship_tiers WHERE event_id = ?", (event_id,))
        tier_rows = cur.fetchall()
        tiers = [
            SponsorshipTier(
                tier_name=tr["tier_name"],
                price_usd=tr["price_usd"],
                perks=json.loads(tr["perks_json"] or "[]"),
                is_available=bool(tr["is_available"]),
            )
            for tr in tier_rows
        ]

        return ConferenceEvent(
            event_id=event_id,
            name=row["name"],
            website_url=row["website_url"],
            location=loc,
            topics=topics,
            event_type=row["event_type"],
            start_date=row["start_date"],
            end_date=row["end_date"],
            cfp=cfp_obj,
            sponsorship_tiers=tiers,
            sponsorship_deadline=row["sponsorship_deadline"],
            source_url=row["source_url"],
            extraction_confidence=row["extraction_confidence"],
            last_verified_timestamp=row["last_verified_timestamp"],
        )

    # ----------------- Submission Drafts & HITL -----------------

    def save_draft(self, draft: AutofillFormDraft) -> None:
        """Persist an application form draft."""
        with self.db.get_connection() as conn:
            cur = conn.cursor()
            cur.execute(
                """
                INSERT OR REPLACE INTO form_submissions (
                    draft_id, event_id, event_name, form_type, fields_json,
                    speaker_id, talk_id, sponsorship_tier, status, human_approver,
                    approved_at, notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    draft.draft_id,
                    draft.event_id,
                    draft.event_name,
                    draft.form_type.value,
                    json.dumps(draft.fields_mapped),
                    draft.speaker_id,
                    draft.talk_id,
                    draft.sponsorship_tier,
                    draft.status.value,
                    draft.human_approver,
                    draft.approved_at,
                    draft.notes,
                ),
            )
            conn.commit()

    def get_draft(self, draft_id: str) -> Optional[AutofillFormDraft]:
        """Fetch form draft by draft ID."""
        with self.db.get_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT * FROM form_submissions WHERE draft_id = ?", (draft_id,))
            r = cur.fetchone()
            if not r:
                return None
            return AutofillFormDraft(
                draft_id=r["draft_id"],
                event_id=r["event_id"],
                event_name=r["event_name"],
                form_type=FormType(r["form_type"]),
                fields_mapped=json.loads(r["fields_json"]),
                speaker_id=r["speaker_id"],
                talk_id=r["talk_id"],
                sponsorship_tier=r["sponsorship_tier"],
                status=SubmissionStatus(r["status"]),
                human_approver=r["human_approver"],
                approved_at=r["approved_at"],
                notes=r["notes"],
            )

    def list_drafts(
        self,
        event_id: Optional[str] = None,
        status: Optional[SubmissionStatus] = None,
    ) -> List[AutofillFormDraft]:
        """List application drafts with optional filters."""
        with self.db.get_connection() as conn:
            cur = conn.cursor()
            query = "SELECT * FROM form_submissions WHERE 1=1"
            params: List[Any] = []
            if event_id:
                query += " AND event_id = ?"
                params.append(event_id)
            if status:
                query += " AND status = ?"
                params.append(status.value)
            query += " ORDER BY created_at DESC"
            cur.execute(query, params)
            rows = cur.fetchall()

            return [
                AutofillFormDraft(
                    draft_id=r["draft_id"],
                    event_id=r["event_id"],
                    event_name=r["event_name"],
                    form_type=FormType(r["form_type"]),
                    fields_mapped=json.loads(r["fields_json"]),
                    speaker_id=r["speaker_id"],
                    talk_id=r["talk_id"],
                    sponsorship_tier=r["sponsorship_tier"],
                    status=SubmissionStatus(r["status"]),
                    human_approver=r["human_approver"],
                    approved_at=r["approved_at"],
                    notes=r["notes"],
                )
                for r in rows
            ]

    def update_draft_status(
        self,
        draft_id: str,
        status: SubmissionStatus,
        approver: str,
        notes: Optional[str] = None,
    ) -> bool:
        """Update draft status upon affirmative human action."""
        now_iso = datetime.now(timezone.utc).isoformat()
        with self.db.get_connection() as conn:
            cur = conn.cursor()
            cur.execute(
                """
                UPDATE form_submissions SET
                    status = ?, human_approver = ?, approved_at = ?, notes = ?
                WHERE draft_id = ?
                """,
                (status.value, approver, now_iso, notes, draft_id),
            )
            conn.commit()
            return cur.rowcount > 0
