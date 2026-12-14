import json
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ai.knowledge import _build_documents, retrieve_disease_advice, search_knowledge
from ai.gemini_vision import explain_classifier_result


class FakeCollection:
    metadata = {"source_mtime_ns": "unchanged"}

    def count(self):
        return 2

    def query(self, **kwargs):
        self.query_args = kwargs
        return {
            "documents": [["Symptoms:\n- Yellow leaves"]],
            "metadatas": [[
                {
                    "disease": "Tomato_Early_blight",
                    "display_name": "Tomato Early Blight",
                    "crop": "tomato",
                    "section": "diagnosis",
                    "section_data": '{"symptoms":["Yellow leaves"]}',
                    "severity": "High",
                }
            ]],
            "distances": [[0.12]],
        }


class KnowledgeSearchTests(unittest.TestCase):
    def test_builds_searchable_sections_with_crop_and_disease_metadata(self):
        ids, documents, metadatas = _build_documents(
            {
                "Tomato_Early_blight": {
                    "display_name": "Tomato Early Blight",
                    "crop": "Tomato",
                    "symptoms": ["Yellow leaves"],
                    "treatment_steps": [{"step": 1, "text": "Remove affected leaves"}],
                }
            }
        )

        self.assertEqual(ids, [
            "Tomato_Early_blight:diagnosis",
            "Tomato_Early_blight:treatment",
        ])
        self.assertIn("Yellow leaves", documents[0])
        self.assertEqual(metadatas[0]["crop"], "tomato")
        self.assertEqual(metadatas[0]["disease"], "Tomato_Early_blight")
        self.assertEqual(
            metadatas[0]["section_data"],
            '{"symptoms": ["Yellow leaves"]}',
        )

    def test_search_filters_by_diagnosis_and_returns_distance(self):
        collection = FakeCollection()
        with patch("ai.knowledge._get_collection", return_value=collection), patch(
            "ai.knowledge._ensure_index"
        ):
            results = search_knowledge(
                "yellow leaves", crop="tomato", disease="Tomato Early Blight"
            )

        self.assertEqual(
            collection.query_args["where"],
            {
                "$and": [
                    {"crop": "tomato"},
                    {"disease": "Tomato_Early_blight"},
                ]
            },
        )
        self.assertEqual(results[0]["distance"], 0.12)
        self.assertEqual(results[0]["section"], "diagnosis")
        self.assertEqual(results[0]["data"]["symptoms"], ["Yellow leaves"])

    def test_reconstructs_initial_advice_from_retrieved_sections(self):
        matches = [
            {
                "disease": "Tomato_Early_blight",
                "section": "diagnosis",
                "data": {"symptoms": ["Yellow leaves"]},
                "severity": "High",
                "distance": 0.2,
            },
            {
                "disease": "Tomato_Early_blight",
                "section": "treatment",
                "data": {
                    "treatment_steps": [{"step": 1, "text": "Remove affected leaves"}],
                    "products": [{"name": "Mancozeb"}],
                },
                "severity": "High",
                "distance": 0.3,
            },
            {
                "disease": "Tomato_Early_blight",
                "section": "prevention",
                "data": {"prevention": ["Rotate crops"]},
                "severity": "High",
                "distance": 0.4,
            },
            {
                "disease": "Tomato_Early_blight",
                "section": "safety",
                "data": {"safety": ["Wear gloves"]},
                "severity": "High",
                "distance": 0.5,
            },
        ]
        with patch("ai.knowledge.search_knowledge", return_value=matches):
            advice = retrieve_disease_advice(
                "Tomato_Early_blight",
                crop="tomato",
            )

        self.assertEqual(advice["symptoms"], ["Yellow leaves"])
        self.assertEqual(advice["treatment_steps"][0]["text"], "Remove affected leaves")
        self.assertEqual(advice["products"][0]["name"], "Mancozeb")
        self.assertEqual(advice["prevention"], ["Rotate crops"])
        self.assertEqual(advice["safety"], ["Wear gloves"])
        self.assertEqual(len(advice["knowledge_sources"]), 4)

    def test_unknown_disease_does_not_return_other_disease_advice(self):
        collection = FakeCollection()
        with patch("ai.knowledge._get_collection", return_value=collection), patch(
            "ai.knowledge._ensure_index"
        ):
            results = search_knowledge(
                "yellow leaves", crop="tomato", disease="Unknown disease"
            )

        self.assertEqual(results, [])
        self.assertFalse(hasattr(collection, "query_args"))

    def test_gemini_explanation_is_grounded_in_retrieved_advice(self):
        response = Mock(status_code=200)
        response.json.return_value = {
            "candidates": [
                {
                    "content": {
                        "parts": [
                            {
                                "text": json.dumps(
                                    {
                                        "display": "Early blight",
                                        "severity": "High",
                                        "cause_type": "fungal",
                                        "brief_explanation": "A fungal disease.",
                                        "advice_summary": "Remove affected leaves.",
                                    }
                                )
                            }
                        ]
                    }
                }
            ]
        }
        advice = {
            "symptoms": ["Yellow leaves"],
            "treatment_steps": [{"step": 1, "text": "Remove affected leaves"}],
            "products": [{"name": "Mancozeb"}],
            "prevention": ["Rotate crops"],
            "safety": ["Wear gloves"],
            "knowledge_sources": [{"disease": "Tomato_Early_blight"}],
        }

        with patch("ai.gemini_vision.GEMINI_API_KEY", "test-key"), patch(
            "ai.gemini_vision.requests.post", return_value=response
        ) as post:
            result = explain_classifier_result(
                {"class_name": "Tomato_Early_blight"}, advice
            )

        prompt = post.call_args.kwargs["json"]["contents"][0]["parts"][0]["text"]
        self.assertIn("ChromaDB-retrieved curated guidance", prompt)
        self.assertIn("Wear gloves", prompt)
        self.assertIn("Do not add products", prompt)
        self.assertEqual(result["advice_summary"], "Remove affected leaves.")


if __name__ == "__main__":
    unittest.main()
