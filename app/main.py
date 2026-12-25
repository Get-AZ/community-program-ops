import sys
from pathlib import Path
_ROOT = str(Path(__file__).resolve().parent.parent)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from app.review_gate import render_followup_review_gate
from app.submissions import render_participant_submission_form
from app.checkin import render_checkin_controls
from app.reporting import render_reporting_dashboard
def _resolve_db_url() -> str:
    import os
    val = st.secrets.get("DATABASE_URL") or os.environ.get("DATABASE_URL")
    if not val:
        raise RuntimeError("DATABASE_URL not found in st.secrets or environment.")
    return str(val)

import os
import re
import pandas as pd
import psycopg
from psycopg.rows import dict_row
import streamlit as st

st.set_page_config(page_title="Community Program Ops", layout="wide")


def get_conn():
    db_url = st.secrets.get("DATABASE_URL") or os.environ["DATABASE_URL"]
    return psycopg.connect(db_url, row_factory=dict_row)


def normalize_org(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.strip().lower()).strip("-")


# --- Sidebar Navigation & Role Gate ---
st.sidebar.title("Program Portal")
view = st.sidebar.radio("Navigate", ["Register & RSVP", "Approved Resources", "Staff Roster (Organizer)"])

if "is_staff" not in st.session_state:
    st.session_state.is_staff = False

with st.sidebar.expander("Organizer Access"):
    passcode = st.text_input("Staff Passcode", type="password")
    if st.button("Unlock Staff View"):
        expected = st.secrets.get("STAFF_PASSCODE", "pilot-admin")
        if passcode == expected:
            st.session_state.is_staff = True
            st.success("Staff view unlocked.")
        else:
            st.error("Invalid passcode.")

# --- View 1: Registration & Event RSVP ---
if view == "Register & RSVP":
    st.title("Workshop Registration & RSVP")

    with get_conn() as conn:
        events = conn.execute(
            "SELECT event_id, slug, title, description, starts_at, capacity FROM events ORDER BY starts_at ASC"
        ).fetchall()

    if not events:
        st.warning("No upcoming events found. Run db/schema.sql first.")
        st.stop()

    event_map = {f"{e['title']} ({e['starts_at'].strftime('%b %d')})": e for e in events}
    selected_label = st.selectbox("Select Event", list(event_map.keys()))
    selected_event = event_map[selected_label]
    st.caption(selected_event["description"])

    with st.form("rsvp_form", clear_on_submit=False):
        col1, col2 = st.columns(2)
        full_name = col1.text_input("Full Name *")
        email = col2.text_input("Email Address *")
        org_name = col1.text_input("Organization / Company (Optional)")
        role_choice = col2.selectbox("Participating As", ["participant", "staff"])

        st.markdown("**Quick Pre-Workshop Baseline (30 seconds)**")
        freq = st.selectbox(
            "How often do you currently use Claude?",
            ["Never", "Monthly", "Weekly", "Daily"],
        )
        confidence = st.slider("Confidence building grounded AI workflows (1 = Beginner, 5 = Advanced)", 1, 5, 2)
        goal = st.text_input("One repetitive workflow you'd like to improve")

        submitted = st.form_submit_button("Confirm Registration & RSVP")

    if submitted:
        if not full_name.strip() or not email.strip():
            st.error("Full name and email are required.")
        else:
            clean_email = email.strip().lower()
            with get_conn() as conn:
                org_id = None
                if org_name.strip():
                    norm = normalize_org(org_name)
                    org_row = conn.execute(
                        """
                        INSERT INTO organizations (name, normalized_name)
                        VALUES (%s, %s)
                        ON CONFLICT (normalized_name)
                        DO UPDATE SET name = EXCLUDED.name, updated_at = NOW()
                        RETURNING organization_id
                        """,
                        (org_name.strip(), norm),
                    ).fetchone()
                    org_id = org_row["organization_id"]

                member_row = conn.execute(
                    """
                    INSERT INTO members (email, full_name, role, organization_id)
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT (email)
                    DO UPDATE SET
                        full_name = EXCLUDED.full_name,
                        role = EXCLUDED.role,
                        organization_id = COALESCE(EXCLUDED.organization_id, members.organization_id),
                        deleted_at = NULL,
                        updated_at = NOW()
                    RETURNING member_id
                    """,
                    (clean_email, full_name.strip(), role_choice, org_id),
                ).fetchone()

                part_row = conn.execute(
                    """
                    INSERT INTO event_participations (
                        event_id, member_id, rsvp_status,
                        baseline_claude_freq, baseline_confidence, baseline_goal
                    )
                    VALUES (%s, %s, 'going', %s, %s, %s)
                    ON CONFLICT (event_id, member_id)
                    DO UPDATE SET
                        rsvp_status = 'going',
                        baseline_claude_freq = EXCLUDED.baseline_claude_freq,
                        baseline_confidence = EXCLUDED.baseline_confidence,
                        baseline_goal = EXCLUDED.baseline_goal,
                        updated_at = NOW()
                    RETURNING participation_id
                    """,
                    (
                        selected_event["event_id"],
                        member_row["member_id"],
                        freq,
                        confidence,
                        goal.strip(),
                    ),
                ).fetchone()
                conn.commit()

            st.success(
                f"You're registered! Member ID: `{member_row['member_id']}` | RSVP ID: `{part_row['participation_id']}`"
            )

# --- View 2: Approved Resource Page ---
elif view == "Approved Resources":
    st.title("Approved Program Resources")
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT title, category, summary, content_markdown, url
            FROM resources
            WHERE is_approved = TRUE
            ORDER BY created_at DESC
            """
        ).fetchall()

    for r in rows:
        with st.container(border=True):
            st.subheader(r["title"])
            st.caption(f"Category: {r['category']}")
            st.write(r["summary"])
            st.markdown(r["content_markdown"])
            if r["url"]:
                st.markdown(f"[Open Reference Link]({r['url']})")

# --- View 3: Staff Roster & Verification View ---
elif view == "Staff Roster (Organizer)":
    st.title("Staff Roster & Event Registrations")
    if not st.session_state.is_staff:
        st.info("Enter the Staff Passcode in the sidebar to inspect registrations and staff members.")
        st.stop()

    with get_conn() as conn:
        staff_rows = conn.execute(
            """
            SELECT m.member_id, m.full_name, m.email, o.name AS organization, m.created_at
            FROM members m
            LEFT JOIN organizations o ON m.organization_id = o.organization_id
            WHERE m.role = 'staff' AND m.deleted_at IS NULL
            ORDER BY m.created_at ASC
            """
        ).fetchall()

        rsvp_rows = conn.execute(
            """
            SELECT
                e.title AS event,
                m.member_id,
                m.full_name,
                m.email,
                o.name AS organization,
                ep.rsvp_status,
                ep.attended,
                ep.baseline_claude_freq,
                ep.baseline_confidence,
                ep.baseline_goal,
                ep.created_at AS registered_at
            FROM event_participations ep
            JOIN members m ON ep.member_id = m.member_id
            JOIN events e ON ep.event_id = e.event_id
            LEFT JOIN organizations o ON m.organization_id = o.organization_id
            WHERE m.deleted_at IS NULL
            ORDER BY ep.created_at DESC
            """
        ).fetchall()

    st.subheader("Organizers & Staff Roster")
    st.dataframe(pd.DataFrame(staff_rows), use_container_width=True)

    st.subheader("Event Registrations & RSVPs")
    st.dataframe(pd.DataFrame(rsvp_rows), use_container_width=True)

render_participant_submission_form(_resolve_db_url())

if st.session_state.get("is_staff"):
    with st.expander("Live Workshop Check-In & 7-Day Exercise (Week 5)", expanded=True):
        render_checkin_controls(_resolve_db_url())
    with st.expander("Follow-Up Review & Approval Gate (Week 3)", expanded=True):
        render_followup_review_gate(_resolve_db_url())
    with st.expander("SQL Reporting & Governance Views (Week 4)", expanded=True):
        render_reporting_dashboard(_resolve_db_url())
