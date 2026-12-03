"""The identity guard (D-193, 58 §4): no second live Entity for an identifier already held.

Live, inside a transaction that is rolled back. Requires NEO4J_PASSWORD.
"""

from __future__ import annotations

import os
import unittest

from GraphRevised import localdb
from GraphRevised.operations import IdentityHeld, load_operations, run_write

TWIN = "chr:entity:test-identity-guard-twin"


def entity(id_, status="proposed"):
    return {"id": id_, "kind": "Event", "label": "identity guard test", "description": None,
            "status": status, "shortLabel": None}


def authority(entity_id, system, identifier, role="entity_identity"):
    return {"entityId": entity_id, "id": f"chr:authority:{system.lower()}:{identifier}", "system": system,
            "identifier": identifier, "label": None, "shortLabel": None, "description": None,
            "retrievedAt": None, "sourceUri": None, "sourceRevision": None, "contentHash": None,
            "rawPayloadUri": None, "role": role, "relation": "closeMatch", "linkStatus": "accepted"}


@unittest.skipUnless(os.environ.get("NEO4J_PASSWORD"), "NEO4J_PASSWORD not set")
class IdentityGuardLiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        from neo4j import GraphDatabase

        cls.operations = load_operations()
        cls.driver = GraphDatabase.driver(localdb.uri(), auth=localdb.auth())
        cls.session = cls.driver.session(database=localdb.database())

    @classmethod
    def tearDownClass(cls) -> None:
        cls.session.close()
        cls.driver.close()

    def setUp(self) -> None:
        self.tx = self.session.begin_transaction()
        held = self.tx.run("""
            MATCH (e:Entity)-[:HAS_AUTHORITY_RECORD {role: 'entity_identity'}]->(r:AuthorityRecord {system: 'Wikidata'})
            WHERE NOT coalesce(e.status, '') IN ['deprecated', 'rejected']
            RETURN e.id AS id, r.identifier AS qid LIMIT 1""").single()
        if held is None:
            self.skipTest("no entity holds a Wikidata identity")
        self.holder, self.qid = held["id"], held["qid"]
        run_write(self.tx, self.operations, "upsert_entity", entity(TWIN))

    def tearDown(self) -> None:
        self.tx.rollback()

    def test_a_held_identifier_is_refused_for_a_second_entity(self):
        with self.assertRaises(IdentityHeld) as caught:
            run_write(self.tx, self.operations, "upsert_authority", authority(TWIN, "Wikidata", self.qid))
        self.assertIn(self.holder, str(caught.exception))

    def test_the_holder_itself_may_write_again(self):
        run_write(self.tx, self.operations, "upsert_authority", authority(self.holder, "Wikidata", self.qid))

    def test_a_crosswalk_link_is_not_an_identity(self):
        run_write(self.tx, self.operations, "upsert_authority",
                  authority(TWIN, "Wikidata", self.qid, role="crosswalk"))

    def test_a_deprecated_holder_does_not_count(self):
        self.tx.run("MATCH (e:Entity {id: $id}) SET e.status = 'deprecated'", id=self.holder)
        run_write(self.tx, self.operations, "upsert_authority", authority(TWIN, "Wikidata", self.qid))


if __name__ == "__main__":
    unittest.main()
