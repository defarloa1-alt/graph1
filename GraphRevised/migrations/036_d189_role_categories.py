"""Migration 036 (2026-11-29): the D-189 event roles get their typeCategory, "role".

    python -m GraphRevised.migrations.036_d189_role_categories [--apply]

D-189 (doc 55 §5) added seventeen roles to curation/event-roles.json (version 5), applied as local
Types by slices.apply_curation. Migration 009 set "role" on the roles of its day; re-running it would
rewrite their decision records, so this sets the category on the D-189 roles only: those whose
manifest entry says it comes from D-189 and that have no category yet. Without --apply it reports and
rolls back. Retry-safe.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

from neo4j import GraphDatabase

from GraphRevised.operations import load_operations, run_write
from GraphRevised.proposals.registry import load_registry
from GraphRevised import localdb

ROOT = Path(__file__).resolve().parents[1]
ROLES = ROOT / "curation" / "event-roles.json"
BY = "Claude for the curator (D-189, approved 2026-11-29)"
BASIS = "A part played in a depicted event (D-138, D-189; curation/event-roles.json)."


def planned() -> list[str]:
    roles = json.loads(ROLES.read_text(encoding="utf-8"))["localEntities"]
    return sorted(r["id"] for r in roles if r["kind"] == "Type" and r.get("from", "").startswith("D-189"))


def migrate(tx, apply_at: str) -> dict:
    operations, registry = load_operations(), load_registry()
    ids = planned()
    rows = tx.run("MATCH (t:Entity:Type) WHERE t.id IN $ids RETURN t.id AS id, t.label AS label, "
                  "t.typeCategory AS category", ids=ids).data()
    done, kept = [], []
    for row in rows:
        if row["category"]:
            kept.append(f"{row['label']}: {row['category']}")
            continue
        run_write(tx, operations, "set_type_category", {
            "id": row["id"], "category": "role", "allowedCategories": sorted(registry.type_categories),
            "decidedAt": apply_at, "decidedBy": BY, "decisionBasis": BASIS})
        done.append(row["label"])
    return {"set": done, "kept": kept, "missing": sorted(set(ids) - {r["id"] for r in rows})}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    driver = GraphDatabase.driver(localdb.uri(), auth=localdb.auth(), notifications_min_severity="OFF")
    try:
        with driver.session(database=localdb.database()) as session:
            tx = session.begin_transaction()
            try:
                result = migrate(tx, datetime.now(timezone.utc).isoformat())
                tx.commit() if args.apply else tx.rollback()
            except BaseException:
                if not tx.closed():
                    tx.rollback()
                raise
    finally:
        driver.close()
    print(f"{'set' if args.apply else 'would set'} 'role' on {len(result['set'])}: {', '.join(result['set'])}")
    if result["kept"]:
        print(f"already categorised (left alone): {', '.join(result['kept'])}")
    if result["missing"]:
        print(f"not in the graph (apply the manifest first): {', '.join(result['missing'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
