from __future__ import annotations

import argparse
import json
from pathlib import Path
import tomllib
import psycopg
from psycopg.rows import dict_row


def main() -> None:
    parser = argparse.ArgumentParser(description="Purge soft-deleted members from sandbox CRM.")
    parser.add_argument("--crm-path", default="sync/.sandbox_crm.json")
    parser.add_argument("--apply", action="store_true", help="Write changes to CRM sandbox file.")
    args = parser.parse_args()

    db_url = tomllib.load(open(".streamlit/secrets.toml", "rb"))["DATABASE_URL"]
    with psycopg.connect(db_url, row_factory=dict_row) as conn:
        pending = conn.execute(
            "SELECT member_id, email, external_crm_id FROM v_pending_deletion_purges"
        ).fetchall()

    crm_file = Path(args.crm_path)
    if not crm_file.exists():
        print(f"CRM file not found: {crm_file}")
        return

    data = json.loads(crm_file.read_text(encoding="utf-8"))
    target_ids = {str(r["member_id"]) for r in pending}
    target_emails = {str(r["email"]).lower() for r in pending if r.get("email")}
    target_crm_ids = {str(r["external_crm_id"]) for r in pending if r.get("external_crm_id")}

    removed = 0
    if isinstance(data, dict) and isinstance(data.get("members"), dict):
        before = len(data["members"])
        data["members"] = {
            k: v
            for k, v in data["members"].items()
            if str(k) not in target_ids
            and str(k) not in target_crm_ids
            and str((v or {}).get("email", "")).lower() not in target_emails
        }
        removed = before - len(data["members"])

    print(f"Pending purges in DB: {len(pending)} | Matching CRM entries: {removed}")
    if args.apply and removed > 0:
        crm_file.write_text(json.dumps(data, indent=2), encoding="utf-8")
        print(f"Updated {crm_file}")
    elif removed > 0:
        print("Dry run only. Pass --apply to persist.")


if __name__ == "__main__":
    main()
