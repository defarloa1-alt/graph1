import unittest

from GraphRevised.discovery.matcher import GraphView, classify, name_key, resolve

WORK = "chr:entity:work-a"
TEXT = "Antony married Octavia, the sister of Octavian, at Rome. Agrippa commanded the left wing."


def view() -> GraphView:
    return GraphView(
        entity_ids={"chr:entity:antony", "chr:entity:octavia", "chr:entity:octavian", "chr:entity:agrippa",
                    "chr:entity:rome", "chr:entity:left-wing", "chr:entity:actium", "chr:entity:sulla"},
        by_name={name_key("Mark Antony"): {"chr:entity:antony"}, name_key("Antony"): {"chr:entity:antony"},
                 name_key("Octavia"): {"chr:entity:octavia"}, name_key("Agrippa"): {"chr:entity:agrippa"},
                 name_key("Caesar"): {"chr:entity:octavian", "chr:entity:julius-caesar"}},
        facts={("chr:entity:antony", "spouseOf", "chr:entity:octavia"): {"chr:entity:work-b"},
               ("chr:entity:agrippa", "commanded", "chr:entity:left-wing"): {WORK}},
        scope={"chr:entity:actium", "chr:entity:antony", "chr:entity:octavian", "chr:entity:agrippa",
               "chr:entity:left-wing"},
        predicates={"spouseOf", "siblingOf", "commanded", "locatedIn", "died"},
        unary={"died"},
    )


def triple(**kw):
    base = {"ref": "1", "subject_name": "Antony", "subject_id": "", "predicate": "spouseOf", "new_predicate": False,
            "object_name": "Octavia", "object_id": "", "quotation": "Antony married Octavia", "lenses": ["social"]}
    return base | kw


class MatcherTests(unittest.TestCase):
    def test_a_fact_another_source_voices_is_existing(self):
        self.assertEqual(classify(triple(), TEXT, WORK, view())["class"], "existing")

    def test_a_fact_this_source_voices_is_left_alone(self):
        t = triple(subject_name="Agrippa", predicate="commanded", object_name="", object_id="chr:entity:left-wing",
                   quotation="Agrippa commanded the left wing")
        self.assertEqual(classify(t, TEXT, WORK, view())["class"], "existingVoice")

    def test_new_with_both_ends_in_scope_is_near(self):
        t = triple(subject_id="chr:entity:octavian", object_id="chr:entity:antony", predicate="siblingOf",
                   quotation="the sister of Octavian")
        self.assertEqual(classify(t, TEXT, WORK, view())["class"], "near")

    def test_new_with_an_end_out_of_scope_is_a_far_lead(self):
        t = triple(subject_id="chr:entity:octavia", object_id="chr:entity:octavian", predicate="siblingOf",
                   quotation="the sister of Octavian")
        self.assertEqual(classify(t, TEXT, WORK, view())["class"], "far")

    def test_an_end_the_graph_lacks_or_an_ambiguous_name_is_unknown(self):
        self.assertEqual(classify(triple(object_name="Fulvia"), TEXT, WORK, view())["class"], "unknownEntity")
        self.assertIsNone(resolve("Caesar", "", view()))

    def test_the_models_id_wins_only_when_the_graph_holds_it(self):
        self.assertEqual(resolve("Caesar", "chr:entity:octavian", view()), "chr:entity:octavian")
        self.assertEqual(resolve("Antony", "chr:entity:made-up", view()), "chr:entity:antony")

    def test_a_quotation_not_in_the_passage_is_set_aside(self):
        self.assertEqual(classify(triple(quotation="Antony wed Octavia"), TEXT, WORK, view())["class"], "setAside")

    def test_a_proposed_predicate_is_a_lead(self):
        self.assertEqual(classify(triple(predicate="marriedAt", new_predicate=True), TEXT, WORK, view())["class"],
                         "newPredicate")
        self.assertEqual(classify(triple(predicate="weddedTo"), TEXT, WORK, view())["class"], "newPredicate")

    def test_a_unary_predicate_needs_no_object(self):
        t = triple(subject_name="Agrippa", predicate="died", object_name="", quotation="Agrippa commanded")
        self.assertEqual(classify(t, TEXT, WORK, view())["class"], "near")

    def test_a_name_in_any_script_keeps_its_letters(self):
        self.assertEqual(name_key("Ἀπόλλων"), name_key("ΑΠΟΛΛΩΝ"))
        self.assertNotEqual(name_key("Ἀπόλλων"), name_key("Ἄρης"))
        self.assertNotEqual(name_key("Ἀπόλλων"), "")
        self.assertEqual(name_key("Cléopâtre"), "cleopatre")
        self.assertEqual(name_key('a "quoted" name'), "a quoted name")


ACT_TEXT = "Antony gave Octavian a hundred ships, and Octavia gave her brother twenty."


def act_view() -> GraphView:
    return view().__class__(**{**view().__dict__, "acts": {"gaveTo": "grant", "builtBy": "building"}})


class ActTests(unittest.TestCase):
    """D-189: a proposed name that is an act is depicted, not drafted as a claim, and never a predicate need."""

    def test_an_act_with_both_ends_in_scope_is_act(self):
        t = triple(predicate="gaveTo", new_predicate=True, object_name="Octavian", object_id="chr:entity:octavian",
                   quotation="Antony gave Octavian")
        out = classify(t, ACT_TEXT, WORK, act_view())
        self.assertEqual((out["class"], out["act"], out["object_id"]), ("act", "grant", "chr:entity:octavian"))

    def test_an_act_with_an_end_out_of_scope_is_far(self):
        t = triple(subject_name="Octavia", predicate="gaveTo", new_predicate=True, object_name="Antony",
                   quotation="Octavia gave her brother")
        self.assertEqual(classify(t, ACT_TEXT, WORK, act_view())["class"], "far")

    def test_an_act_naming_an_entity_the_graph_lacks_is_unknown(self):
        t = triple(predicate="gaveTo", new_predicate=True, object_name="Herod", quotation="Antony gave Octavian")
        self.assertEqual(classify(t, ACT_TEXT, WORK, act_view())["class"], "unknownEntity")

    def test_an_act_with_an_ambiguous_name_is_unknown(self):
        t = triple(predicate="gaveTo", new_predicate=True, object_name="Caesar", quotation="Antony gave Octavian")
        self.assertEqual(classify(t, ACT_TEXT, WORK, act_view())["class"], "unknownEntity")

    def test_a_name_in_no_family_stays_a_predicate_need(self):
        t = triple(predicate="marriedAt", new_predicate=True, quotation="Antony gave Octavian")
        self.assertEqual(classify(t, ACT_TEXT, WORK, act_view())["class"], "newPredicate")

    def test_a_registry_predicate_is_never_read_as_an_act(self):
        v = act_view().__class__(**{**act_view().__dict__, "acts": {"siblingOf": "grant"}})
        t = triple(subject_id="chr:entity:octavian", object_id="chr:entity:antony", predicate="siblingOf",
                   quotation="the sister of Octavian")
        self.assertEqual(classify(t, TEXT, WORK, v)["class"], "near")

    def test_the_act_families_file_names_each_name_once_and_only_known_roles(self):
        import json
        from pathlib import Path

        from GraphRevised.discovery.matcher import ACT_FAMILIES, load_acts
        root = Path(__file__).resolve().parents[1]
        families = json.loads(ACT_FAMILIES.read_text(encoding="utf-8"))["families"]
        names = [n for f in families for n in (*f["names"], *f["passiveNames"])]
        self.assertEqual(len(names), len(set(names)))
        self.assertEqual(len(load_acts()), len(names))
        roles = {e["id"] for e in json.loads((root / "curation" / "event-roles.json").read_text(encoding="utf-8"))
                 ["localEntities"]}
        used = {r for f in families for r in (f["subjectRole"], f["objectRole"], *f["otherRoles"]) if r}
        self.assertEqual(used - roles, set())
        from GraphRevised.proposals.registry import load_registry
        self.assertEqual(set(names) & set(load_registry().predicates), set())

    def test_the_drafter_is_told_an_act_is_to_be_depicted(self):
        from GraphRevised.proposals.passage_reader import act_role_hints, indexed_line
        t = triple(subject_id="chr:entity:antony", predicate="gaveTo", object_name="Octavian",
                   object_id="chr:entity:octavian", quotation="Antony gave Octavian") | {"class": "act", "act": "grant"}
        line = indexed_line(t, act_role_hints())
        self.assertIn("[an act: gift or grant; roles it may take: chr:entity:role-grantor", line)
        self.assertNotIn("[an act", indexed_line(t | {"class": "near"}, act_role_hints()))


CAESAR_TEXT = "Caesar crossed the sea. Agrippa served under Caesar, as Caesar and Pompey had once fought."
ALIASES = {
    "names": [{"entity": "chr:entity:octavian", "name": "Caesar", "during": {"from": -44, "to": -27},
               "readings": [{"source": WORK, "refs": {"from": "16.1", "to": "87.4"}}]},
              {"entity": "chr:entity:not-in-graph", "name": "Agrippa",
               "readings": [{"source": WORK, "refs": {"from": "1.1"}}]}],
    "corrections": [{"source": WORK, "ref": "62.3", "name": "Caesar", "quotation": "as Caesar and Pompey",
                     "entity": "chr:entity:sulla"},
                    {"source": WORK, "ref": "62.3", "name": "Caesar", "quotation": "Agrippa served under Caesar",
                     "entity": "chr:entity:octavian"}],
}


def caesar(ref, **kw):
    from GraphRevised.discovery.matcher import for_passage
    t = triple(subject_name="Agrippa", predicate="siblingOf", object_name="Caesar", quotation="Agrippa served under Caesar")
    return classify(t | kw, CAESAR_TEXT, WORK, for_passage(view(), WORK, ref, ALIASES))


class SourceAliasTests(unittest.TestCase):
    """D-189: a name may hold within one source only, over a span of its refs."""

    def test_a_reading_resolves_a_bare_name_within_its_span(self):
        self.assertEqual(caesar("30.4")["object_id"], "chr:entity:octavian")
        self.assertEqual(caesar("16.1")["object_id"], "chr:entity:octavian")  # inclusive

    def test_outside_the_span_or_another_source_the_name_stays_ambiguous(self):
        from GraphRevised.discovery.matcher import for_passage
        self.assertEqual(caesar("15.1")["class"], "unknownEntity")
        self.assertEqual(caesar("88.1")["class"], "unknownEntity")
        t = triple(subject_name="Agrippa", predicate="siblingOf", object_name="Caesar", quotation="Agrippa served under Caesar")
        other = classify(t, CAESAR_TEXT, "chr:entity:work-b", for_passage(view(), "chr:entity:work-b", "30.4", ALIASES))
        self.assertEqual(other["class"], "unknownEntity")

    def test_the_models_held_id_wins_over_a_reading(self):
        self.assertEqual(caesar("30.4", object_id="chr:entity:sulla")["object_id"], "chr:entity:sulla")

    def test_a_correction_wins_over_the_models_id_for_its_quotation_only(self):
        fixed = caesar("62.3", object_id="chr:entity:sulla")
        self.assertEqual(fixed["object_id"], "chr:entity:octavian")
        other = caesar("62.3", object_id="", quotation="as Caesar and Pompey")
        self.assertEqual(other["object_id"], "chr:entity:sulla")

    def test_an_entity_the_graph_lacks_is_ignored(self):
        from GraphRevised.discovery.matcher import for_passage
        self.assertEqual(for_passage(view(), WORK, "2.1", ALIASES).readings, {})

    def test_a_non_numeric_ref_takes_no_spanned_reading_but_a_whole_source_one(self):
        from GraphRevised.discovery.matcher import in_refs
        self.assertEqual(caesar("preface")["class"], "unknownEntity")
        self.assertTrue(in_refs("preface", {}))
        self.assertTrue(in_refs("12.3", {}))

    def test_the_proposed_entities_are_gods_never_actors(self):
        import json
        from pathlib import Path
        from GraphRevised.proposals.registry import load_registry
        manifest = json.loads((Path(__file__).resolve().parents[1] / "curation" / "d189-entities.json")
                              .read_text(encoding="utf-8"))
        self.assertEqual((manifest["status"], manifest["approvedBy"]), ("proposed", None))
        kinds = load_registry().entity_kinds
        entries = manifest["identities"] + manifest["localEntities"]
        for item in entries:
            self.assertIn(item["kind"], kinds, item["id"])
            self.assertTrue(item["review"]["why"], item["id"])
        gods = {i["id"] for i in entries if i["kind"] == "Deity"}
        self.assertEqual(len(gods), 8)
        for entry in json.loads((Path(__file__).resolve().parents[1] / "curation" / "source-aliases.json")
                                .read_text(encoding="utf-8"))["names"]:
            if entry["entity"] in {i["id"] for i in entries}:
                self.assertIn("pending", entry, entry["id"])

    def test_the_curated_file_is_well_formed(self):
        from GraphRevised.discovery.matcher import in_refs, load_source_aliases, ref_key
        from GraphRevised.proposals.validator import normalize
        data = load_source_aliases()
        self.assertEqual(data["decision"], "D-189")
        self.assertEqual(len({e["id"] for e in data["names"]}), len(data["names"]))
        for entry in data["names"]:
            if "during" in entry:  # a person's name: when he bore it
                self.assertLess(entry["during"]["from"], entry["during"]["to"])
                self.assertTrue(entry["during"]["basis"])
            self.assertTrue(entry["entity"].startswith("chr:entity:") and entry["readings"], entry["id"])
            for reading in entry["readings"]:
                self.assertTrue(reading["basis"])
                if reading["refs"]:
                    self.assertIsNotNone(ref_key(reading["refs"]["from"]))
                    self.assertLessEqual(ref_key(reading["refs"]["from"]), ref_key(reading["refs"]["to"]))
        seen = set()
        for c in data["corrections"]:
            key = (c["source"], c["ref"], c["quotation"])
            self.assertNotIn(key, seen)
            seen.add(key)
            self.assertTrue(c["basis"] and c["recordedBy"])
            self.assertTrue(normalize(c["quotation"]))
        self.assertTrue(in_refs("50.12.3", {"from": "50.1.1", "to": "51.27.3"}))
        self.assertFalse(in_refs("52.1.1", {"from": "50.1.1", "to": "51.27.3"}))


if __name__ == "__main__":
    unittest.main()


class SplitListTests(unittest.TestCase):
    """A list end becomes one triple per item (curator, 2026-12-02: "split list")."""

    def test_a_list_object_splits_into_one_triple_per_item(self):
        from GraphRevised.discovery.matcher import split_lists
        t = triple(object_name="Octavia, Agrippa and Rome", quotation="Antony married Octavia")
        parts = split_lists(t, view())
        self.assertEqual([p["object_name"] for p in parts], ["Octavia", "Agrippa", "Rome"])
        self.assertTrue(all(p["quotation"] == t["quotation"] for p in parts))
        self.assertTrue(all(p["splitFrom"]["object_name"] == "Octavia, Agrippa and Rome" for p in parts))

    def test_an_oxford_comma_list_splits(self):
        from GraphRevised.discovery.matcher import list_parts
        self.assertEqual(list_parts("Phoenicia, Syria, and Cilicia"), ["Phoenicia", "Syria", "Cilicia"])

    def test_a_clause_after_a_comma_is_not_a_list(self):
        from GraphRevised.discovery.matcher import list_parts
        self.assertEqual(list_parts("Ptolemy, whom they named Caesarion"), [])

    def test_a_name_the_graph_holds_whole_is_not_split(self):
        from GraphRevised.discovery.matcher import split_lists
        v = view()
        v.by_name[name_key("Antony and Octavia")] = {"chr:entity:antony"}
        self.assertEqual(len(split_lists(triple(object_name="Antony and Octavia"), v)), 1)

    def test_a_single_name_is_left_as_it_is(self):
        from GraphRevised.discovery.matcher import split_lists
        t = triple()
        self.assertEqual(split_lists(t, view()), [t])
