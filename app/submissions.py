from pathlib import Path
from urllib.parse import urlparse
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
import psycopg
from psycopg.rows import dict_row
import streamlit as st


def normalize_submission_url(raw_url: str) -> str:
    cleaned = (raw_url or "").strip()
    if not cleaned:
        raise ValueError("Please enter a link to your 7-day exercise repository, gist, or doc.")
    if cleaned.lower().startswith("http://"):
        cleaned = "https://" + cleaned[7:]
    elif "://" not in cleaned:
        cleaned = "https://" + cleaned

    parsed = urlparse(cleaned)
    if parsed.scheme != "https" or not parsed.netloc or "." not in parsed.netloc:
        raise ValueError("Enter a valid URL (for example: https://github.com/username/repo).")
    return cleaned



def verify_url_reachable(url: str, timeout: float = 4.0) -> None:
    req = Request(url, method="HEAD", headers={"User-Agent": "community-program-ops/1.0"})
    try:
        with urlopen(req, timeout=timeout) as resp:
            if resp.status >= 400:
                raise ValueError(f"Link returned HTTP {resp.status}. Please check that the URL is public and exists.")
    except HTTPError as exc:
        if exc.code == 404:
            raise ValueError("That page returned 404 (not found). Please verify the repository or doc link.") from exc
    except URLError as exc:
        raise ValueError("Could not reach that host. Check the domain and try again.") from exc


def render_participant_submission_form(db_url: str) -> None:
    st.subheader("Submit 7-Day Workshop Exercise")
    st.caption("Already attended? Log your completed exercise link directly using your registered email.")

    with psycopg.connect(db_url, row_factory=dict_row) as conn:
        events = conn.execute(
            "SELECT event_id, title FROM events ORDER BY title"
        ).fetchall()

    if not events:
        return

    event_map = {e["title"]: e["event_id"] for e in events}
    with st.form("participant_7day_submission_form", clear_on_submit=False):
        selected_title = st.selectbox("Workshop", list(event_map.keys()), key="sub_event_select")
        email_input = st.text_input("Registered Email Address *", placeholder="you@example.com")
        url_input = st.text_input("7-Day Exercise Link *", placeholder="https://github.com/username/project")
        submitted = st.form_submit_button("Submit 7-Day Exercise")

    if submitted:
        email_clean = (email_input or "").strip().lower()
        if not email_clean:
            st.error("Please enter the email address you used to register.")
            return
        try:
            normalized_url = normalize_submission_url(url_input)
            verify_url_reachable(normalized_url)
        except ValueError as exc:
            st.error(str(exc))
            return

        with psycopg.connect(db_url, row_factory=dict_row) as conn:
            row = conn.execute(
                """
                SELECT ep.participation_id, m.full_name
                FROM event_participations ep
                JOIN members m ON m.member_id = ep.member_id
                WHERE ep.event_id = %s
                  AND LOWER(m.email) = %s
                  AND m.deleted_at IS NULL
                """,
                (event_map[selected_title], email_clean),
            ).fetchone()

            if not row:
                st.error("No active registration found for that email and workshop.")
                return

            conn.execute(
                """
                UPDATE event_participations
                SET followup_submission_url = %s,
                    followup_completed = TRUE,
                    updated_at = NOW()
                WHERE participation_id = %s
                """,
                (normalized_url, row["participation_id"]),
            )
        st.success(f"Logged 7-day exercise for {row['full_name']}: {normalized_url}")
        st.rerun()
