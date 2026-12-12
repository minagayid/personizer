from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest import TestCase

from app.runtime import ApprovalStore, Runtime


class ApprovalTests(TestCase):
    def setUp(self):
        self.store = ApprovalStore()
        self.runtime = Runtime(role="operator", approvals=self.store)
        self.step = {
            "tool": "simulate_schedule",
            "arguments": {"fixture_id": "fixture-001"},
        }
        self.token = self.store.issue({"session_id": "demo", **self.step})

    def assert_denied(self, result):
        self.assertEqual(result["state"], "awaiting_approval")
        self.assertIsNone(result["answer"])
        self.assertIsNone(result["trace"][-1]["result"])
        self.assertEqual(result["trace"][-1]["error"], "human_approval_required")
        self.assertEqual(result["external_actions"], [])
        self.assertNotIn(self.token, str(result))

    def test_changed_arguments_burn_approval(self):
        changed = {**self.step, "arguments": {"fixture_id": "fixture-002"}}
        self.assert_denied(self.runtime.run([changed], "demo", self.token))
        self.assert_denied(self.runtime.run([self.step], "demo", self.token))

    def test_changed_session_preserves_trace_without_stale_answer(self):
        read = {**self.step, "tool": "retrieve_protocol"}
        result = self.runtime.run([read, self.step], "other", self.token)
        self.assertTrue(result["trace"][0]["result"]["synthetic"])
        self.assert_denied(result)
        self.assert_denied(self.runtime.run([self.step], "demo", self.token))

    def test_read_approval_cannot_authorize_scheduling(self):
        proposal = {**self.step, "session_id": "demo", "tool": "retrieve_protocol"}
        token = self.store.issue(proposal)
        self.assert_denied(self.runtime.run([self.step], "demo", token))

    def test_non_string_token_is_denied(self):
        self.assert_denied(self.runtime.run([self.step], "demo", [self.token]))

    def test_concurrent_requests_have_one_winner(self):
        ready = Barrier(2)

        def attempt():
            ready.wait(timeout=5)
            return self.runtime.run([self.step], "demo", self.token)

        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(attempt) for _ in range(2)]
            results = [future.result() for future in futures]
        self.assertCountEqual(
            [r["state"] for r in results], ["completed", "awaiting_approval"]
        )
        for result in results:
            if result["state"] == "completed":
                self.assertTrue(result["answer"]["simulated_schedule"])
                self.assertEqual(result["external_actions"], [])
            else:
                self.assert_denied(result)
        self.assert_denied(self.runtime.run([self.step], "demo", self.token))

    def test_trace_retains_approved_fixture_after_caller_edit(self):
        result = self.runtime.run([self.step], "demo", self.token)
        self.step["arguments"]["fixture_id"] = "fixture-002"
        self.assertEqual(result["trace"][0]["arguments"]["fixture_id"], "fixture-001")
