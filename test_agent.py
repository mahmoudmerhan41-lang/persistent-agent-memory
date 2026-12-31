import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app import MemoryStore, PersistentAgent, verify_completion, demo


class TestMemoryWithEvidence(unittest.TestCase):
    def test_remember_requires_a_source(self):
        store = MemoryStore()
        with self.assertRaises(ValueError):
            store.remember("a fact with no evidence", source="  ")

    def test_recall_finds_by_keyword_and_keeps_source(self):
        store = MemoryStore()
        store.remember("Remote Agentic AI role opened", source="job alert", tags=["job"])
        hits = store.recall("agentic job")
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0].source, "job alert")

    def test_selective_forgetting_by_tag(self):
        store = MemoryStore()
        store.remember("old job lead", source="alert", tags=["job"])
        store.remember("portfolio note", source="check", tags=["github"])
        self.assertEqual(store.forget(tag="job"), 1)
        self.assertEqual(len(store.all()), 1)


class TestDoneIsNotEvidence(unittest.TestCase):
    def test_missing_evidence_is_not_done(self):
        result = verify_completion(["repo_url", "files_uploaded"],
                                   {"files_uploaded": True})
        self.assertFalse(result.verified)

    def test_empty_evidence_is_not_done(self):
        result = verify_completion(["repo_url"], {"repo_url": "  "})
        self.assertFalse(result.verified)

    def test_full_evidence_is_done(self):
        result = verify_completion(
            ["repo_url", "files_uploaded"],
            {"repo_url": "https://github.com/example/repo", "files_uploaded": True})
        self.assertTrue(result.verified)


class TestPersistentAgent(unittest.TestCase):
    def test_attention_budget_blocks_same_day_repeat(self):
        memory = MemoryStore()
        agent = PersistentAgent(memory)
        agent.add_goal("github portfolio project")
        memory.remember("project uploaded", source="repo check",
                        tags=["github", "portfolio", "project"])
        self.assertEqual(len(agent.wake_up(now=1_800_000_000)), 1)
        self.assertEqual(agent.wake_up(now=1_800_000_000 + 3600), [])

    def test_goal_only_completes_with_verified_evidence(self):
        agent = PersistentAgent(MemoryStore())
        goal = agent.add_goal("github portfolio project")
        agent.complete_goal("github portfolio project",
                            ["repo_url"], {"repo_url": ""})
        self.assertFalse(goal.done)
        agent.complete_goal("github portfolio project",
                            ["repo_url"], {"repo_url": "https://github.com/x/y"})
        self.assertTrue(goal.done)

    def test_demo_runs_end_to_end(self):
        result = demo()
        self.assertTrue(result["first_wake_updates"])
        self.assertEqual(result["second_wake_same_day_updates"], [])
        self.assertFalse(result["weak_claim_verified"])
        self.assertTrue(result["strong_claim_verified"])


if __name__ == "__main__":
    unittest.main()
