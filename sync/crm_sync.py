from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass
from typing import Protocol


def canonical_payload_hash(payload: dict) -> str:
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


class TransientSyncError(Exception):
    """Retryable CRM sandbox error (rate limit, timeout, 5xx)."""


class CrmSandboxClient(Protocol):
    def upsert_company(self, payload: dict) -> str: ...
    def upsert_contact(self, payload: dict) -> str: ...
    def upsert_activity(self, payload: dict) -> str: ...
    def list_ids(self, entity_type: str) -> set[str]: ...


@dataclass
class SyncResult:
    status: str
    external_crm_id: str | None
    attempts: int
    error: str | None = None


def sync_with_retry(
    entity_type: str,
    payload: dict,
    client: CrmSandboxClient,
    max_attempts: int = 3,
    base_delay_sec: float = 0.25,
) -> SyncResult:
    for attempt in range(1, max_attempts + 1):
        try:
            if entity_type == "organization":
                ext_id = client.upsert_company(payload)
            elif entity_type == "member":
                ext_id = client.upsert_contact(payload)
            elif entity_type == "participation":
                ext_id = client.upsert_activity(payload)
            else:
                raise ValueError(f"Unsupported entity_type: {entity_type}")
            return SyncResult(status="SYNCED", external_crm_id=ext_id, attempts=attempt)
        except TransientSyncError as exc:
            if attempt == max_attempts:
                return SyncResult(status="FAILED", external_crm_id=None, attempts=attempt, error=str(exc))
            time.sleep(base_delay_sec * (2 ** (attempt - 1)))
    return SyncResult(status="FAILED", external_crm_id=None, attempts=max_attempts, error="unknown")
