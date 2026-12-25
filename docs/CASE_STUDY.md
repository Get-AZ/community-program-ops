# Case Study: Community Program Operations & Analytics Platform

## 1. Problem & System Architecture
Community workshop programs often break down across disconnected registration forms, manual CRM updates, unverified AI follow-ups, and ad-hoc attendance spreadsheets. Over a 6-week build, I designed and shipped an end-to-end operations platform backed by **PostgreSQL 16**, **Python 3.15**, **Streamlit**, and an **idempotent CRM sync worker**.

- **Relational Core (`db/schema.sql`):** Normalized UUID entities (`members`, `organizations`, `events`, `event_participations`, `resources`) with soft-delete governance (`deleted_at`) and pre-workshop baseline capture (`baseline_claude_freq`, `baseline_confidence`, `baseline_goal`).
- **Role-Scoped UI (`app/`):** Public registration, resource hub, and self-service 7-day exercise submission paired with a passcode-gated staff workspace for live check-ins, human-in-the-loop follow-up approval, and SQL reporting views.
- **SQL Reporting & Governance (`sql/week4_reporting_and_governance.sql`):** Four read-only views (`v_workshop_funnel`, `v_draft_eval_summary`, `v_sync_health`, `v_pending_deletion_purges`) plus `scripts/purge_deleted_crm.py` to propagate member deletions into the CRM sandbox.

## 2. Idempotent CRM Sync & Failure Recovery
To prevent duplicate CRM records during retries or network interruptions, `sync/crm_sync.py` and `sync/worker.py` record deterministic payload hashes and `external_crm_id` mappings in `sync_ledger`:
- **Zero-Duplicate Replay:** Re-running `python -m sync.worker` across 12 synced records (`4` organizations, `4` members, `4` participations) produces `0` duplicate CRM entries.
- **Retry Backoff & Reconciliation:** Simulated sync failures increment `attempt_count` with exponential backoff and reconcile cleanly on recovery (`10/10` unit tests passing in `pytest`).

## 3. Claude Follow-Up Workflow & Human-in-the-Loop Evaluation
Using `ai/draft_followup.py` and the Week 3 **Follow-Up Review & Approval Gate**, organizers compared deterministic template drafts against resource-grounded Claude drafts across 8 evaluated drafts (4 participants):

| Mode | Total Drafts | Approved | Avg Edits Needed | Total Factual Errors |
| :--- | :---: | :---: | :---: | :---: |
| **Claude (Grounded)** | 4 | 4 | 2.00 | 1 |
| **Template Baseline** | 4 | 4 | 0.50 | 3 |

- **Key Takeaway:** Grounded Claude drafts reduced factual errors by **67%** (`1` vs. `3`) while personalizing follow-ups to each participant's baseline confidence and workflow goal. Keeping an explicit human approval gate before send prevented unreviewed hallucinations from reaching attendees.

## 4. Live Pilot Results & Week 6 Iteration
- **Pilot Funnel (`Practical Claude Workflows for Builders`):**
  - **Registrations / RSVPs:** `8` / `8`
  - **Live Check-Ins:** `8` (`100%` of active roster checked in via Week 5 staff controls)
  - **Approved Follow-Ups:** `4` participants
  - **7-Day Exercise Submissions:** Tracked end-to-end in `v_workshop_funnel.exercise_submissions`
- **Post-Pilot Usability Iteration (Week 6):**
  - Added participant self-service 7-day exercise submission (`app/submissions.py`) so attendees can log links by registered email without staff intervention.
  - Added automatic `http://` ? `https://` normalization and URL validation (`tests/test_submission_url.py`).
  - Un-nested the Week 3, Week 4, and Week 5 staff panels into top-level expanders for faster live session operations.
