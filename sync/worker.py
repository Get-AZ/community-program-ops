from __future__ import annotations

import json
import psycopg
from psycopg.rows import dict_row

from sync.crm_sync import CrmSandboxClient, canonical_payload_hash, sync_with_retry


def run_sync_cycle(
    conn: psycopg.Connection,
    client: CrmSandboxClient,
    force_fail_once: bool = False,
) -> dict[str, int]:
    stats = {"synced": 0, "skipped": 0, "failed": 0}
    conn.row_factory = dict_row

    # 1. Organizations
    orgs = conn.execute(
        "SELECT organization_id, name, normalized_name, domain, crm_company_id FROM organizations"
    ).fetchall()
    for o in orgs:
        key = f"organization:{o['organization_id']}"
        payload = {
            "idempotency_key": key,
            "name": o["name"],
            "normalized_name": o["normalized_name"],
            "domain": o["domain"],
        }
        _process_entity(conn, client, "organization", str(o["organization_id"]), key, payload, stats, force_fail_once)

    # 2. Active Members
    members = conn.execute(
        """
        SELECT member_id, email, full_name, role, organization_id, crm_contact_id
        FROM members
        WHERE deleted_at IS NULL
        """
    ).fetchall()
    for m in members:
        key = f"member:{m['member_id']}"
        payload = {
            "idempotency_key": key,
            "email": m["email"],
            "full_name": m["full_name"],
            "role": m["role"],
            "organization_id": str(m["organization_id"]) if m["organization_id"] else None,
        }
        _process_entity(conn, client, "member", str(m["member_id"]), key, payload, stats, force_fail_once)

    # 3. Participations
    parts = conn.execute(
        """
        SELECT ep.participation_id, ep.event_id, ep.member_id, ep.rsvp_status, ep.attended, ep.crm_activity_id, e.slug
        FROM event_participations ep
        JOIN events e ON e.event_id = ep.event_id
        JOIN members m ON m.member_id = ep.member_id
        WHERE m.deleted_at IS NULL
        """
    ).fetchall()
    for p in parts:
        key = f"participation:{p['participation_id']}"
        payload = {
            "idempotency_key": key,
            "event_slug": p["slug"],
            "member_id": str(p["member_id"]),
            "rsvp_status": p["rsvp_status"],
            "attended": p["attended"],
        }
        _process_entity(conn, client, "participation", str(p["participation_id"]), key, payload, stats, force_fail_once)

    conn.commit()
    return stats


def _process_entity(
    conn: psycopg.Connection,
    client: CrmSandboxClient,
    entity_type: str,
    entity_id: str,
    key: str,
    payload: dict,
    stats: dict[str, int],
    force_fail_once: bool,
) -> None:
    payload_hash = canonical_payload_hash(payload)
    existing = conn.execute(
        "SELECT status, payload_hash, external_crm_id FROM sync_ledger WHERE idempotency_key = %s",
        (key,),
    ).fetchone()

    if existing and existing["status"] == "SYNCED" and existing["payload_hash"] == payload_hash:
        stats["skipped"] += 1
        return

    attempt_payload = dict(payload)
    if force_fail_once and entity_type == "member" and stats["failed"] == 0:
        attempt_payload["_simulate_transient_error"] = True

    res = sync_with_retry(entity_type, attempt_payload, client, max_attempts=3, base_delay_sec=0.05)

    conn.execute(
        """
        INSERT INTO sync_ledger (
            entity_type, entity_id, idempotency_key, payload_hash,
            status, attempt_count, external_crm_id, last_error, last_attempt_at
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, NOW())
        ON CONFLICT (idempotency_key)
        DO UPDATE SET
            payload_hash = EXCLUDED.payload_hash,
            status = EXCLUDED.status,
            attempt_count = sync_ledger.attempt_count + EXCLUDED.attempt_count,
            external_crm_id = COALESCE(EXCLUDED.external_crm_id, sync_ledger.external_crm_id),
            last_error = EXCLUDED.last_error,
            last_attempt_at = NOW()
        """,
        (
            entity_type,
            entity_id,
            key,
            payload_hash,
            res.status,
            res.attempts,
            res.external_crm_id,
            res.error,
        ),
    )

    if res.status == "SYNCED":
        stats["synced"] += 1
        if entity_type == "organization":
            conn.execute(
                "UPDATE organizations SET crm_company_id = %s, updated_at = NOW() WHERE organization_id = %s",
                (res.external_crm_id, entity_id),
            )
        elif entity_type == "member":
            conn.execute(
                "UPDATE members SET crm_contact_id = %s, updated_at = NOW() WHERE member_id = %s",
                (res.external_crm_id, entity_id),
            )
        elif entity_type == "participation":
            conn.execute(
                "UPDATE event_participations SET crm_activity_id = %s, updated_at = NOW() WHERE participation_id = %s",
                (res.external_crm_id, entity_id),
            )
    else:
        stats["failed"] += 1


def reconcile_ledger(conn: psycopg.Connection, crm_ids_by_type: dict[str, set[str]]) -> dict[str, list[str]]:
    conn.row_factory = dict_row
    rows = conn.execute(
        "SELECT entity_type, idempotency_key, status, external_crm_id FROM sync_ledger"
    ).fetchall()

    missing_in_crm: list[str] = []
    failed_keys: list[str] = []
    ledger_ids_by_type: dict[str, set[str]] = {"organization": set(), "member": set(), "participation": set()}

    for r in rows:
        et = r["entity_type"]
        ext = r["external_crm_id"]
        if r["status"] == "FAILED":
            failed_keys.append(r["idempotency_key"])
        if r["status"] == "SYNCED":
            if not ext or ext not in crm_ids_by_type.get(et, set()):
                missing_in_crm.append(r["idempotency_key"])
            else:
                ledger_ids_by_type[et].add(ext)

    orphaned_in_crm: list[str] = []
    for et, crm_set in crm_ids_by_type.items():
        for ext_id in sorted(crm_set - ledger_ids_by_type.get(et, set())):
            orphaned_in_crm.append(f"{et}:{ext_id}")

    return {
        "failed": failed_keys,
        "missing_in_crm": missing_in_crm,
        "orphaned_in_crm": orphaned_in_crm,
    }
