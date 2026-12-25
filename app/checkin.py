from __future__ import annotations

from app.submissions import normalize_submission_url

import psycopg
from psycopg.rows import dict_row
import streamlit as st


def render_checkin_controls(db_url: str) -> None:
    st.caption("Mark attendees as checked in and log 7-day exercise submissions.")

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
              ep.followup_completed,
              ep.followup_submission_url,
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
        col_check, col_url, col_save = st.columns([2, 3, 1])
        with col_check:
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

        with col_url:
            sub_url = st.text_input(
                "7-day exercise URL",
                value=row["followup_submission_url"] or "",
                placeholder="https://github.com/... or gist/doc link",
                key=f"sub_url_{pid}",
                label_visibility="collapsed",
            )

        with col_save:
            done_flag = bool(row["followup_completed"])
            btn_label = "Completed ?" if done_flag else "Log Exercise"
            if st.button(btn_label, key=f"save_sub_{pid}"):
                try:
                    cleaned_url = normalize_submission_url(sub_url) if sub_url.strip() else None
                except ValueError as exc:
                    st.error(str(exc))
                    st.stop()
                is_completed = bool(cleaned_url) or not done_flag
                with psycopg.connect(db_url) as conn:
                    conn.execute(
                        """
                        UPDATE event_participations
                        SET followup_submission_url = %s,
                            followup_completed = %s,
                            updated_at = NOW()
                        WHERE participation_id = %s
                        """,
                        (cleaned_url, is_completed, row["participation_id"]),
                    )
                st.rerun()
