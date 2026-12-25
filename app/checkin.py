from __future__ import annotations

import psycopg
from psycopg.rows import dict_row
import streamlit as st


def render_checkin_controls(db_url: str) -> None:
    st.subheader("Live Workshop Check-In (Week 5)")
    st.caption("Mark attendees as checked in so v_workshop_funnel.check_ins updates live.")

    with psycopg.connect(db_url, row_factory=dict_row) as conn:
        rows = conn.execute(
            """
            SELECT
              ep.participation_id,
              e.title AS event_title,
              m.full_name,
              m.email,
              ep.rsvp_status,
              ep.attended,
              ep.baseline_claude_freq,
              ep.baseline_confidence
            FROM event_participations ep
            JOIN events e ON e.event_id = ep.event_id
            JOIN members m ON m.member_id = ep.member_id
            WHERE m.deleted_at IS NULL
            ORDER BY e.title, m.full_name
            """
        ).fetchall()

    if not rows:
        st.info("No active participations found.")
        return

    for row in rows:
        pid = str(row["participation_id"])
        label = f"{row['full_name']} ({row['email']}) ? RSVP: {row['rsvp_status'] or 'none'}"
        checked = st.checkbox(
            label,
            value=bool(row["attended"]),
            key=f"checkin_{pid}",
        )
        if checked != bool(row["attended"]):
            with psycopg.connect(db_url) as conn:
                conn.execute(
                    """
                    UPDATE event_participations
                    SET attended = %s, updated_at = NOW()
                    WHERE participation_id = %s
                    """,
                    (checked, row["participation_id"]),
                )
            st.rerun()
