-- Week 4: SQL Reporting Views & Soft-Deletion Governance

CREATE OR REPLACE VIEW v_workshop_funnel AS
SELECT
  e.event_id,
  e.title AS event_title,
  COUNT(ep.participation_id) AS registrations,
  COUNT(ep.participation_id) FILTER (WHERE ep.rsvp_status IS NOT NULL) AS rsvps,
  COUNT(ep.participation_id) FILTER (WHERE ep.attended IS TRUE) AS check_ins,
  COUNT(DISTINCT de.participation_id) FILTER (WHERE de.status = 'APPROVED') AS approved_followups,
  COUNT(ep.participation_id) FILTER (WHERE ep.followup_completed IS TRUE) AS exercise_submissions
FROM events e
LEFT JOIN event_participations ep ON ep.event_id = e.event_id
LEFT JOIN members m ON m.member_id = ep.member_id AND m.deleted_at IS NULL
LEFT JOIN draft_evaluations de ON de.participation_id = ep.participation_id
GROUP BY e.event_id, e.title;

CREATE OR REPLACE VIEW v_draft_eval_summary AS
SELECT
  mode,
  COUNT(*) AS total_drafts,
  COUNT(*) FILTER (WHERE status = 'APPROVED') AS approved_drafts,
  COUNT(*) FILTER (WHERE status = 'REJECTED') AS rejected_drafts,
  ROUND(AVG(drafting_seconds)::numeric, 4) AS avg_drafting_seconds,
  ROUND(AVG(edits_needed_count)::numeric, 2) AS avg_edits_needed,
  COALESCE(SUM(factual_errors_count), 0) AS total_factual_errors
FROM draft_evaluations
GROUP BY mode;

CREATE OR REPLACE VIEW v_sync_health AS
SELECT
  entity_type,
  status,
  COUNT(*) AS records,
  COALESCE(MAX(attempt_count), 0) AS max_attempts,
  MAX(COALESCE(last_attempt_at, created_at)) AS last_recorded_at
FROM sync_ledger
GROUP BY entity_type, status
ORDER BY entity_type, status;

-- Soft-delete propagation check: lists deleted members still referenced in sync_ledger
CREATE OR REPLACE VIEW v_pending_deletion_purges AS
SELECT
  m.member_id,
  m.email,
  m.deleted_at,
  sl.sync_id,
  sl.external_crm_id,
  sl.status AS sync_status
FROM members m
LEFT JOIN sync_ledger sl
  ON sl.entity_type = 'member'
 AND sl.entity_id = m.member_id
WHERE m.deleted_at IS NOT NULL;
