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


if __name__ == "__main__":
    unittest.main()
