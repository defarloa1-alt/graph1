"""Migration 037 (2026-12-02): the lands of the Donations of Alexandria, from the passage that names them.

    python -m GraphRevised.migrations.037_donations_territories [--apply]

Plutarch, Antony 54.4 names nine lands Antony gave Cleopatra and her children in 34 BC; the graph held
none of them, so the Donations could not be drafted (curator, 2026-12-02: "unblock", and Pleiades for the
territories). Each is proposed here as a Place from that stored passage, given its Pleiades record as a
crosswalk, and linked to that record's Location in the gazetteer, as migration 035 did:

| Place | Pleiades | Which record, and why |
|---|---|---|
| Cyprus | 707498 | the island; the Roman province (981516) came later |
| Libya | 716588 | the region; Dio 49.41.3 names the part given as "the Cyrenaica in Libya" (373777) |
| Coele Syria | 678096 | the Hellenistic term for the region, as Plutarch uses it |
| Armenia | 874350 | the region of Artavasdes II's kingdom; Armenia Maior (863747) is the later province's name |
| Media | 874597 | Media Atropatene: its king was Antony's ally, and Dio 49.40.2 betroths his daughter to Alexander; greater Media (903080) was Parthian |
| Parthia | 952097 | the region of the Arsacids, "when he should have subdued it"; the Parthian empire as a state is 590282460 |
| Phoenicia | 678334 | the region (Pleiades id as Wikidata gives it for Phoenicia, Q41642) |
| Syria | 1306 | the region (Barrington Atlas 1 K3) |
| Cilicia | 628957 | the region; the Roman province (981514) is a separate record |

Which record answers to the passage's name is a reading, so every entity, record link and location
link stays proposed for the curator. Pleiades records are CC BY 3.0. Without --apply it reports and
rolls back. Retry-safe.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from neo4j import GraphDatabase

from GraphRevised import localdb
from GraphRevised.adapters.wikidata_statements import REPOSITORY_ROOT
from GraphRevised.operations import load_operations, run_write
from GraphRevised.proposals.entities import propose_entity

ROOT = Path(__file__).resolve().parents[1]
DUMP = ROOT / "cache" / "pleiades" / "pleiades-places-latest.json.gz"
BY = "curator request (entered by Claude, 2026-12-02)"
PLUTARCH_54_4 = "chr:observation:perseus:tlg0007.tlg058.perseus-eng2:54.4:70427323"
PLACES = [  # label, phrase that names it, Pleiades id, the record's title, why this record
    ("Cyprus", "Egypt, Cyprus", "707498", "Cyprus (island)", "the island; the Roman province (981516) came later"),
    ("Libya", "Cyprus, Libya", "716588", "Libya",
     "the region; Dio 49.41.3 names the part given as \"the Cyrenaica in Libya\" (Pleiades 373777)"),
    ("Coele Syria", "and Coele Syria", "678096", "Coele Syria", "the Hellenistic term for the region, as Plutarch uses it"),
    ("Armenia", "allotted Armenia", "874350", "Armenia (region)",
     "the region of Artavasdes II's kingdom; Armenia Maior (863747) is the later province's name"),
    ("Media", "Armenia, Media", "874597", "Media Atropatene",
     "Media Atropatene: its king was Antony's ally and Dio 49.40.2 betroths his daughter to Alexander; "
     "greater Media (903080) was Parthian"),
    ("Parthia", "Media and Parthia", "952097", "Parthyene/Parthia",
     "the region of the Arsacids, \"when he should have subdued it\"; the Parthian empire as a state is 590282460"),
    ("Phoenicia", "to Ptolemy Phoenicia", "678334", "Phoenicia",
     "the region (Pleiades id as Wikidata gives it for Phoenicia, Q41642)"),
    ("Syria", "Phoenicia, Syria", "1306", "Syria", "the region (Barrington Atlas 1 K3)"),
    ("Cilicia", "and Cilicia", "628957", "Cilicia", "the region; the Roman province (981514) is a separate record"),
]


def quotation(tx, observation: str, phrase: str) -> str:
    """The phrase as the stored passage has it."""
    text = tx.run("MATCH (o:SourceObservation {id: $id}) RETURN o.passageText AS t", id=observation).single()["t"]
    if phrase not in text:
        raise SystemExit(f"{phrase!r} is not in {observation}")
    return phrase


def migrate(tx, operations) -> dict:
    metadata = json.loads((DUMP.parent / "metadata.json").read_text(encoding="utf-8"))["files"][DUMP.name]
    report = []
    for label, phrase, pid, title, why in PLACES:
        location = f"chr:location:pleiades:{pid}"
        if not tx.run("MATCH (x:Location {id: $id}) RETURN count(x) AS n", id=location).single()["n"]:
            raise SystemExit(f"no Location {location}: load the gazetteer first")
        quote = quotation(tx, PLUTARCH_54_4, phrase)
        entity = propose_entity(tx, operations, kind="Place", label=label, proposed_by=BY, observation_id=PLUTARCH_54_4,
                                quotation=quote, note=f"Place named as \"{label}\" (the Donations of Alexandria)")
        run_write(tx, operations, "upsert_authority", {
            "entityId": entity["id"], "id": f"chr:authority:pleiades:{pid}", "system": "Pleiades", "identifier": pid,
            "label": f"{title} in Pleiades (Pleiades {pid})", "shortLabel": f"Pleiades: {title}",
            "description": f"Pleiades place {pid}, {title} (CC BY 3.0), from the Pleiades dump of {metadata['lastModified'][:10]}. Chosen for {label}: {why}.",
            "retrievedAt": metadata["retrievedAt"], "sourceUri": f"https://pleiades.stoa.org/places/{pid}",
            "sourceRevision": None, "contentHash": metadata["sha256"],
            "rawPayloadUri": DUMP.resolve().relative_to(REPOSITORY_ROOT).as_posix(),
            "role": "crosswalk", "relation": "closeMatch", "linkStatus": "proposed",
        })
        run_write(tx, operations, "link_place_locations", {"rows": [
            {"entity": entity["id"], "location": location, "status": "proposed", "basis": f"Pleiades {pid} (crosswalk)"}]})
        report.append({"place": label, "entity": entity["id"], "created": entity["created"], "pleiades": pid,
                       "quotation": quote, "nearby": [c["label"] for c in entity["candidates"]][:3]})
    return {"places": report}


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
                report = migrate(tx, load_operations())
                tx.commit() if args.apply else tx.rollback()
            except BaseException:
                if not tx.closed():
                    tx.rollback()
                raise
    finally:
        driver.close()
    print("applied" if args.apply else "dry run, rolled back")
    print(json.dumps(report, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
