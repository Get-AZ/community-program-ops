CREATE EXTENSION IF NOT EXISTS "pgcrypto";

CREATE TABLE IF NOT EXISTS organizations (
    organization_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL,
    normalized_name TEXT NOT NULL UNIQUE,
    domain TEXT,
    crm_company_id TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS members (
    member_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email TEXT NOT NULL UNIQUE,
    full_name TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'participant' CHECK (role IN ('participant', 'staff')),
    organization_id UUID REFERENCES organizations(organization_id) ON DELETE SET NULL,
    crm_contact_id TEXT,
    deleted_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS events (
    event_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    slug TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    description TEXT,
    starts_at TIMESTAMPTZ NOT NULL,
    location_or_link TEXT NOT NULL,
    capacity INT NOT NULL DEFAULT 30,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS event_participations (
    participation_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    event_id UUID NOT NULL REFERENCES events(event_id) ON DELETE CASCADE,
    member_id UUID NOT NULL REFERENCES members(member_id) ON DELETE CASCADE,
    rsvp_status TEXT NOT NULL DEFAULT 'going' CHECK (rsvp_status IN ('going', 'waitlist', 'cancelled')),
    attended BOOLEAN NOT NULL DEFAULT FALSE,
    baseline_claude_freq TEXT,
    baseline_confidence INT CHECK (baseline_confidence BETWEEN 1 AND 5),
    baseline_goal TEXT,
    followup_completed BOOLEAN NOT NULL DEFAULT FALSE,
    followup_submission_url TEXT,
    crm_activity_id TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (event_id, member_id)
);

CREATE TABLE IF NOT EXISTS resources (
    resource_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    slug TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    category TEXT NOT NULL,
    summary TEXT NOT NULL,
    content_markdown TEXT NOT NULL,
    url TEXT,
    is_approved BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS sync_ledger (
    sync_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    entity_type TEXT NOT NULL CHECK (entity_type IN ('member', 'organization', 'participation')),
    entity_id UUID NOT NULL,
    idempotency_key TEXT NOT NULL UNIQUE,
    payload_hash TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'PENDING' CHECK (status IN ('PENDING', 'SYNCED', 'FAILED')),
    attempt_count INT NOT NULL DEFAULT 0,
    external_crm_id TEXT,
    last_error TEXT,
    last_attempt_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

INSERT INTO events (slug, title, description, starts_at, location_or_link, capacity)
VALUES (
    'claude-ops-pilot-1',
    'Practical Claude Workflows for Builders (Pilot Workshop)',
    'Hands-on 60-minute session covering grounded prompting, structured outputs, and human-in-the-loop verification.',
    NOW() + INTERVAL '28 days',
    'Zoom (link sent after RSVP)',
    25
)
ON CONFLICT (slug) DO NOTHING;

INSERT INTO resources (slug, title, category, summary, content_markdown, url)
VALUES (
    'grounded-prompting-checklist',
    'Grounded Prompting & Verification Checklist',
    'Workshop Core Guide',
    'Three rules for keeping Claude anchored to approved source documents without hallucinating.',
    E'1. Provide explicit source blocks.\n2. Require exact source citations.\n3. Instruct Claude to output MISSING_DATA instead of guessing.',
    'https://docs.anthropic.com'
)
ON CONFLICT (slug) DO NOTHING;
