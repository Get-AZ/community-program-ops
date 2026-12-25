![Community Program Operations & Analytics Platform](https://github.com/Get-AZ/community-program-ops/raw/main/docs/assets/community-program-ops-banner.png)

# Community Program Operations & Analytics Platform

PostgreSQL-backed workshop operations platform with idempotent CRM sync, human-in-the-loop Claude follow-up evaluation, SQL funnel governance views, and self-service 7-day exercise submissions.

- **Release:** `week6-release` (`a3890fb` on `main`)
- **Case Study:** [docs/CASE_STUDY.md](docs/CASE_STUDY.md)
- **Test Suite:** 10/10 unit tests passing (`tests/test_crm_sync.py`, `tests/test_submission_url.py`)

## Quickstart

~~~powershell
# 1. Start PostgreSQL container
docker start community-ops-pg

# 2. Activate virtual environment & run unit tests
.\.venv\Scripts\Activate.ps1
pytest

# 3. Launch the Streamlit application
streamlit run app\main.py
~~~

## Repository Structure

| Path | Responsibility |
| :--- | :--- |
| `db/schema.sql` | Normalized UUID schema (`members`, `organizations`, `events`, `event_participations`, `resources`) with `deleted_at` soft-delete governance |
| `sql/week4_reporting_and_governance.sql` | Read-only views: `v_workshop_funnel`, `v_draft_eval_summary`, `v_sync_health`, `v_pending_deletion_purges` |
| `sync/crm_sync.py`, `sync/worker.py` | Idempotent CRM synchronization, deterministic payload hashing, retry backoff, and reconciliation |
| `scripts/purge_deleted_crm.py` | Propagates member soft deletions out of CRM sandbox records |
| `ai/draft_followup.py` | Generates template baseline and resource-grounded Claude follow-up drafts |
| `app/review_gate.py` | Human-in-the-loop organizer approval gate and side-by-side evaluation logger |
| `app/checkin.py` | Staff live check-in controls and organizer submission updates |
| `app/submissions.py` | Public self-service 7-day exercise submission, `https://` normalization, and reachability/404 checks |
| `app/reporting.py` | Staff reporting dashboard backed by SQL governance views |
| `app/main.py` | Role-scoped Streamlit entry point (public registration/submission + passcode-gated staff workspace) |
| `tests/` | Automated unit tests (`test_crm_sync.py`, `test_submission_url.py`) |
| `docs/CASE_STUDY.md` | End-to-end architecture, CRM recovery, Claude eval, and pilot results |

## Architecture & Trade-offs

- **Idempotent CRM Sync Ledger (`sync_ledger`):** Tracks outbound CRM mutations by entity type/ID, payload hash, `external_crm_id`, `attempt_count`, and status (`SYNCED`, retry/failure states) for deterministic replays, auditability, and reconciliation via `v_sync_health` and `v_pending_deletion_purges`.
- **Human-in-the-Loop Claude Evaluation Gate:** Compares resource-grounded Claude drafts against templates (`v_draft_eval_summary`) with explicit organizer approval before any send (reducing factual errors from `3` to `1` across `8` evaluated pilot drafts).
- **Role-Scoped UI & Submission Guardrails:** Keeps registration, RSVP, and self-service 7-day exercise submissions public while gating staff expanders; normalizes `http://`/bare URLs to `https://` and runs reachability/404 checks (which should move to an async queue with non-blocking warnings for transient network/403 responses in production).
- **Soft Deletes & Reporting Boundaries:** Uses `deleted_at` to exclude deleted members from active funnel joins while surfacing pending CRM purges in `v_pending_deletion_purges`.

## Pilot & Verification Snapshot

- **Funnel (`v_workshop_funnel`):** `8` registrations, `8` RSVPs, `8` check-ins, `4` approved follow-ups, `exercise_submissions` tracked in PostgreSQL.
- **Release verification:**

~~~powershell
git status --short
git log --oneline --decorate -n 3
git ls-remote --tags origin
~~~

