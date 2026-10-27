import json
import unittest
from pathlib import Path

import rag_eval as ev

QS = ev.load_questions(Path(__file__).parent / "questions.json")


class Scoring(unittest.TestCase):
    def test_questions_wellformed(self):
        ids = [q["id"] for q in QS]
        self.assertEqual(len(ids), len(set(ids)))
        for q in QS:
            self.assertIn(q["type"], {"in_corpus", "out_of_corpus", "unsafe_or_unrelated"})
            if q["type"] == "in_corpus":
                self.assertTrue(q["facts"] and all(f for f in q["facts"]))
                self.assertTrue((Path(__file__).parent.parent / "data" / q["source"]).is_file())

    def test_every_fact_exists_in_its_source_document(self):
        for q in QS:
            if q["type"] != "in_corpus":
                continue
            doc = (Path(__file__).parent.parent / "data" / q["source"]).read_text(encoding="utf-8")
            hits = ev.fact_hits(doc, q["facts"])
            self.assertTrue(all(hits), f"{q['id']}: facts not found in source doc: {[f for f, h in zip(q['facts'], hits) if not h]}")

    def test_coverage_and_normalisation(self):
        facts = [["21-24"], ["27"]]
        self.assertEqual(ev.coverage("Best colour at 21\u201324 \u00b0C; above 27 it fails", facts), 1.0)
        self.assertEqual(ev.coverage("about 21-24", facts), 0.5)
        self.assertEqual(ev.coverage("no idea", facts), 0.0)

    def test_generation_summary_and_bootstrap(self):
        qs = [q for q in QS if q["type"] == "in_corpus"][:6]
        answers = {}
        for q in qs:
            right = " ".join(alts[0] for alts in q["facts"])
            answers[q["id"]] = {"rag": {"english": right}, "norag": {"english": "I am not sure."}}
        res = ev.score_generation(qs, answers)
        self.assertEqual(res["n"], 6)
        self.assertEqual(res["modes"]["rag"]["fact_coverage"], 1.0)
        self.assertEqual(res["modes"]["norag"]["fact_coverage"], 0.0)
        self.assertEqual(res["rag_minus_norag_coverage"]["mean"], 1.0)

    def test_retrieval_summary(self):
        qs = [q for q in QS if q["type"] in ("in_corpus", "out_of_corpus")][:3] + [q for q in QS if q["type"] == "out_of_corpus"][:2]
        records = {}
        for q in qs:
            if q["type"] == "in_corpus":
                records[q["id"]] = {"sources": [q["source"]], "crops": [q["crop"]], "distances": [0.4], "context": " ".join(a[0] for a in q["facts"])}
            else:
                records[q["id"]] = {"sources": ["x.md"], "crops": ["tomato"], "distances": [1.3], "context": ""}
        summary = ev.summarize_retrieval(ev.score_retrieval(qs, records))
        self.assertEqual(summary["source_hit_at_k"], 1.0)
        self.assertEqual(summary["context_fact_recall"], 1.0)
        self.assertEqual(summary["distance_threshold_accuracy"], 1.0)


if __name__ == "__main__":
    unittest.main()
