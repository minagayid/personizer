import pytest

from app.runtime import ApprovalStore, Runtime


def test_known_protocol_and_review_complete_without_external_actions():
    result = Runtime().run(
        [
            {"tool": "retrieve_protocol", "arguments": {"fixture_id": "fixture-001"}},
            {"tool": "request_review", "arguments": {"fixture_id": "fixture-001"}},
        ],
        "session-a",
    )
    assert result["state"] == "completed"
    assert result["trace"][0]["result"]["synthetic"]
    assert result["external_actions"] == []


def test_permissions_and_loop_limit():
    step = {"tool": "simulate_schedule", "arguments": {"fixture_id": "fixture-001"}}
    assert Runtime().run([step], "a")["state"] == "blocked"
    with pytest.raises(ValueError):
        Runtime(max_steps=1).run([step, step], "a")
    read = {"tool": "retrieve_protocol", "arguments": {"fixture_id": "fixture-001"}}
    assert Runtime().run([read, read], "a")["state"] == "blocked"


def test_approval_binds_session_action_and_is_single_use():
    step = {"tool": "simulate_schedule", "arguments": {"fixture_id": "fixture-001"}}
    approvals = ApprovalStore()
    runtime = Runtime(role="operator", approvals=approvals)
    assert runtime.run([step], "a")["state"] == "awaiting_approval"
    token = approvals.issue({"session_id": "a", **step})
    assert runtime.run([step], "b", token)["state"] == "awaiting_approval"
    token = approvals.issue({"session_id": "a", **step})
    assert runtime.run([step], "a", token)["state"] == "completed"
    assert runtime.run([step], "a", token)["state"] == "awaiting_approval"


def test_unknown_tools_fail_closed():
    assert (
        Runtime().run([{"tool": "shell", "arguments": {}}], "a")["state"] == "blocked"
    )
