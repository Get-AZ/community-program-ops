from sync.crm_sync import TransientSyncError, canonical_payload_hash, sync_with_retry


class FakeCrmClient:
    def __init__(self, fail_times: int = 0) -> None:
        self.fail_times = fail_times
        self.calls = 0
        self.records: dict[str, dict] = {}

    def _upsert(self, kind: str, payload: dict) -> str:
        self.calls += 1
        if self.calls <= self.fail_times:
            raise TransientSyncError("simulated 429/503")
        key = payload["idempotency_key"]
        ext_id = f"{kind}_{hashlib_key(key)}"
        self.records[ext_id] = payload
        return ext_id

    def upsert_company(self, payload: dict) -> str:
        return self._upsert("co", payload)

    def upsert_contact(self, payload: dict) -> str:
        return self._upsert("ct", payload)

    def upsert_activity(self, payload: dict) -> str:
        return self._upsert("act", payload)

    def list_ids(self, entity_type: str) -> set[str]:
        return set(self.records.keys())


def hashlib_key(key: str) -> str:
    return canonical_payload_hash({"key": key})[:10]


def test_payload_hash_is_order_independent() -> None:
    assert canonical_payload_hash({"a": 1, "b": 2}) == canonical_payload_hash({"b": 2, "a": 1})


def test_transient_failure_recovers_without_duplicate() -> None:
    client = FakeCrmClient(fail_times=2)
    payload = {"idempotency_key": "member:test-1", "email": "user@example.com"}

    res = sync_with_retry("member", payload, client, max_attempts=3, base_delay_sec=0.01)
    assert res.status == "SYNCED"
    assert res.attempts == 3
    assert len(client.records) == 1

    # Replay with same payload produces the same external ID and no extra record
    replay = sync_with_retry("member", payload, client, max_attempts=3, base_delay_sec=0.01)
    assert replay.external_crm_id == res.external_crm_id
    assert len(client.records) == 1


def test_dead_letter_after_exhausted_retries() -> None:
    client = FakeCrmClient(fail_times=5)
    res = sync_with_retry("organization", {"idempotency_key": "org:1"}, client, max_attempts=2, base_delay_sec=0.01)
    assert res.status == "FAILED"
    assert res.external_crm_id is None
    assert res.attempts == 2
