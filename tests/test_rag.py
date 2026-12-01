import unittest
from unittest.mock import patch

from backend.rag import SYSTEM_PROMPT, chat
from backend.retrieval.models import SearchHit
from backend.retrieval.rrf import fuse_rankings


class FusionTests(unittest.TestCase):
    def test_fusion_uses_ranks_and_rewards_agreement(self):
        lexical = [SearchHit("lexical", 650.0, 1), SearchHit("shared", 0.01, 2)]
        semantic = [SearchHit("shared", 0.96, 1), SearchHit("semantic", 0.92, 2)]

        hits = fuse_rankings(lexical, semantic)

        self.assertEqual([hit.item_id for hit in hits], ["shared", "lexical", "semantic"])
        self.assertEqual([hit.rank for hit in hits], [1, 2, 3])
        self.assertAlmostEqual(hits[0].score, 1 / 61 + 1 / 62)
        self.assertEqual(fuse_rankings([], []), [])


class ChatTests(unittest.TestCase):
    def test_baseline_skips_retrieval_and_calls_model_boundary(self):
        query = "How long is the TrailTag warranty?"
        with (
            patch("backend.rag.retrieve_sources") as retrieve,
            patch("backend.rag.generate", return_value="A generated answer.") as generate,
        ):
            response = chat(query, "pre")

        retrieve.assert_not_called()
        self.assertEqual(response["sources"], [])
        self.assertEqual(response["status"], "generated")
        self.assertEqual(response["answer"], "A generated answer.")
        self.assertEqual(response["messages"], [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": query},
        ])
        generate.assert_called_once_with(response["messages"])

    def test_demo_questions_use_real_retrieval_and_add_evidence_to_model_input(self):
        cases = (
            ("How long is the TrailTag warranty?", "TrailTag warranty", "18-month"),
            ("Can I keep logging data where there is no internet?", "Offline recording", "14 days"),
        )
        for query, expected_title, expected_fact in cases:
            with self.subTest(query=query), patch("backend.rag.generate", return_value=None) as generate:
                baseline = chat(query, "pre")
                augmented = chat(query, "rag")

                self.assertEqual(baseline["status"], "preview")
                self.assertEqual(augmented["status"], "preview")
                self.assertEqual(augmented["query"], query)
                self.assertEqual(baseline["messages"][1], augmented["messages"][1])
                self.assertNotIn(expected_fact, baseline["messages"][0]["content"])
                self.assertEqual(augmented["sources"][0]["title"], expected_title)
                self.assertIn(expected_fact, augmented["messages"][0]["content"])
                self.assertIn(expected_fact, augmented["answer"])
                self.assertTrue(augmented["answer"].endswith("[1]"))
                self.assertLessEqual(len(augmented["sources"]), 3)
                generate.assert_called_with(augmented["messages"])

    def test_semantic_retrieval_can_supply_a_passage_without_keyword_matches(self):
        with patch("backend.rag.generate", return_value=None):
            response = chat("Can it still collect data with no signal?", "rag")

        source = response["sources"][0]
        self.assertEqual(source["title"], "Offline recording")
        self.assertIsNone(source["bm25"])
        self.assertEqual(source["semantic"]["rank"], 1)

    def test_no_candidates_gets_an_insufficient_evidence_preview(self):
        with patch("backend.rag.generate", return_value=None):
            response = chat("Who was the first emperor of Rome?", "rag")

        self.assertEqual(response["sources"], [])
        self.assertIn("couldn’t find", response["answer"])
        self.assertTrue(response["messages"][0]["content"].endswith("[]"))


if __name__ == "__main__":
    unittest.main()
