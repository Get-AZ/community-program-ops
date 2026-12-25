from __future__ import annotations

import psycopg
from psycopg.rows import dict_row
import streamlit as st


def render_followup_review_gate(db_url: str) -> None:
    st.subheader("Organizer Follow-Up Review & Approval Gate")
    st.caption("Human-in-the-loop gate: review grounded drafts, log evaluation metrics, and approve before any send.")

    with psycopg.connect(db_url, row_factory=dict_row) as conn:
        summary = conn.execute(
            """
            SELECT
              mode,
              COUNT(*) AS drafts,
              COUNT(*) FILTER (WHERE status = 'APPROVED') AS approved,
              ROUND(AVG(drafting_seconds), 4) AS avg_sec,
              ROUND(AVG(edits_needed_count), 2) AS avg_edits,
              COALESCE(SUM(factual_errors_count), 0) AS factual_errors
            FROM draft_evaluations
            GROUP BY mode
            ORDER BY mode
            """
        ).fetchall()

        if summary:
            st.markdown("#### Side-by-Side Evaluation Metrics")
            st.dataframe(summary, use_container_width=True, hide_index=True)

        drafts = conn.execute(
            """
            SELECT
              de.eval_id,
              de.participation_id,
              de.mode,
              de.subject,
              de.draft_body,
              de.approved_body,
              de.cited_resources,
              de.drafting_seconds,
              de.edits_needed_count,
              de.factual_errors_count,
              de.reviewer_notes,
              de.status,
              m.full_name,
              m.email,
              ep.baseline_goal
            FROM draft_evaluations de
            JOIN event_participations ep ON ep.participation_id = de.participation_id
            JOIN members m ON m.member_id = ep.member_id
            WHERE m.deleted_at IS NULL
            ORDER BY m.full_name ASC, de.mode ASC
            """
        ).fetchall()

        staff_rows = conn.execute(
            "SELECT member_id, full_name, email FROM members WHERE role = 'staff' AND deleted_at IS NULL ORDER BY created_at ASC"
        ).fetchall()

    if not drafts:
        st.info("No follow-up drafts found in draft_evaluations yet.")
        return

    reviewer_map = {f"{s['full_name']} ({s['email']})": str(s["member_id"]) for s in staff_rows}
    selected_reviewer = st.selectbox(
        "Reviewing Organizer",
        options=list(reviewer_map.keys()) if reviewer_map else ["Unassigned Staff"],
    )
    reviewer_id = reviewer_map.get(selected_reviewer)

    for row in drafts:
        eval_id = str(row["eval_id"])
        badge = "? APPROVED" if row["status"] == "APPROVED" else f"? {row['status']}"
        header = f"{row['full_name']} ? [{row['mode'].upper()}] ? {badge}"

        with st.expander(header, expanded=(row["status"] != "APPROVED")):
            st.write(f"**Recipient:** {row['email']} | **Goal:** {row['baseline_goal'] or 'MISSING_DATA'}")
            st.write(f"**Cited Resources:** {', '.join(row['cited_resources']) or 'None'} | **Drafting Time:** {row['drafting_seconds']}s")

            with st.form(key=f"review_form_{eval_id}"):
                edited_body = st.text_area(
                    "Approved Message Body (edit before approving)",
                    value=row["approved_body"] or row["draft_body"],
                    height=180,
                )
                col1, col2 = st.columns(2)
                edits_needed = col1.number_input(
                    "Edits Needed Count",
                    min_value=0,
                    max_value=50,
                    value=int(row["edits_needed_count"] or 0),
                    step=1,
                )
                factual_errors = col2.number_input(
                    "Factual Errors Count",
                    min_value=0,
                    max_value=20,
                    value=int(row["factual_errors_count"] or 0),
                    step=1,
                )
                notes = st.text_input(
                    "Reviewer Notes",
                    value=row["reviewer_notes"] or "",
                    placeholder="Note tone, grounding accuracy, or missing data handling...",
                )
                c_app, c_rej = st.columns(2)
                approve_clicked = c_app.form_submit_button("Approve & Save")
                reject_clicked = c_rej.form_submit_button("Reject Draft")

                if approve_clicked or reject_clicked:
                    new_status = "APPROVED" if approve_clicked else "REJECTED"
                    with psycopg.connect(db_url) as conn:
                        conn.execute(
                            """
                            UPDATE draft_evaluations
                            SET approved_body = %s,
                                edits_needed_count = %s,
                                factual_errors_count = %s,
                                reviewer_notes = %s,
                                status = %s,
                                reviewed_by = %s,
                                reviewed_at = NOW()
                            WHERE eval_id = %s
                            """,
                            (
                                edited_body.strip(),
                                int(edits_needed),
                                int(factual_errors),
                                notes.strip() or None,
                                new_status,
                                reviewer_id,
                                eval_id,
                            ),
                        )
                        conn.commit()
                    st.success(f"Saved {new_status} for {row['full_name']} ({row['mode']}).")
                    st.rerun()
