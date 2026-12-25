CREATE TABLE IF NOT EXISTS draft_evaluations (
    eval_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    participation_id UUID NOT NULL REFERENCES event_participations(participation_id) ON DELETE CASCADE,
    mode TEXT NOT NULL CHECK (mode IN ('template', 'claude')),
    subject TEXT NOT NULL,
    draft_body TEXT NOT NULL,
    approved_body TEXT,
    cited_resources TEXT[] NOT NULL DEFAULT '{}',
    drafting_seconds NUMERIC(8, 4) NOT NULL,
    edits_needed_count INT NOT NULL DEFAULT 0,
    factual_errors_count INT NOT NULL DEFAULT 0,
    reviewer_notes TEXT,
    status TEXT NOT NULL DEFAULT 'PENDING_REVIEW' CHECK (status IN ('PENDING_REVIEW', 'APPROVED', 'REJECTED')),
    reviewed_by UUID REFERENCES members(member_id),
    reviewed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);