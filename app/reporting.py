from __future__ import annotations

import psycopg
from psycopg.rows import dict_row
import streamlit as st


def render_reporting_dashboard(db_url: str) -> None:
    st.subheader("SQL Reporting & Governance Views (Week 4)")
    st.caption("Read-only views over PostgreSQL funnel metrics, draft evaluations, CRM sync health, and soft-delete purges.")

    with psycopg.connect(db_url, row_factory=dict_row) as conn:
        funnel = conn.execute("SELECT * FROM v_workshop_funnel ORDER BY event_title").fetchall()
        eval_summary = conn.execute("SELECT * FROM v_draft_eval_summary ORDER BY mode").fetchall()
        sync_health = conn.execute("SELECT * FROM v_sync_health").fetchall()
        pending_purges = conn.execute(
            "SELECT * FROM v_pending_deletion_purges ORDER BY deleted_at DESC"
        ).fetchall()

    st.markdown("#### Funnel & Attendance (`v_workshop_funnel`)")
    if funnel:
        st.dataframe(funnel, use_container_width=True, hide_index=True)
    else:
        st.info("No workshop funnel rows.")

    st.markdown("#### Draft Evaluation Summary (`v_draft_eval_summary`)")
    if eval_summary:
        st.dataframe(eval_summary, use_container_width=True, hide_index=True)
    else:
        st.info("No evaluation summary rows.")

    st.markdown("#### CRM Sync Health (`v_sync_health`)")
    if sync_health:
        st.dataframe(sync_health, use_container_width=True, hide_index=True)
    else:
        st.info("No sync ledger rows.")

    st.markdown("#### Pending Deletion Purges (`v_pending_deletion_purges`)")
    if pending_purges:
        st.dataframe(pending_purges, use_container_width=True, hide_index=True)
    else:
        st.success("No soft-deleted members pending CRM purge.")
