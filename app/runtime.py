"""Deterministic local workflow sandbox. No dynamic code, network or real patient data."""

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from hashlib import sha256
from time import perf_counter
from uuid import uuid4

SYNTHETIC_PROTOCOLS = {
    "fixture-001": "Synthetic intake: collect fictional case ID, retrieve protocol, request human review.",
    "fixture-002": "Synthetic research: check source provenance before summarizing evidence.",
}
SKILLS = {"protocol-review": ("retrieve_protocol", "request_review")}
PERMISSIONS = {
    "analyst": {"retrieve_protocol", "request_review"},
    "operator": {"retrieve_protocol", "request_review", "simulate_schedule"},
}


@dataclass
class ApprovalStore:
    """Single-use approvals bound to exact proposals. Trusted local human seam only."""

    tokens: dict = field(default_factory=dict, repr=False)

    @staticmethod
    def digest(proposal):
        return sha256(
            json.dumps(proposal, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()

    def issue(self, proposal):
        token = uuid4().hex
        self.tokens[token] = self.digest(proposal)
        return token

    def consume(self, token, proposal):
        if not isinstance(token, str):
            return False
        # A mismatched attempt must also consume the token.
        expected = self.tokens.pop(token, None)
        return expected is not None and expected == self.digest(proposal)


class Runtime:
    def __init__(self, role="analyst", max_steps=8, approvals=None):
        if role not in PERMISSIONS or not 1 <= max_steps <= 20:
            raise ValueError("Unsupported role or step limit")
        self.role, self.max_steps = role, max_steps
        self.approvals = approvals or ApprovalStore()

    def run(self, steps, session_id, approval_token=None):
        if not isinstance(session_id, str) or not session_id or len(session_id) > 80:
            raise ValueError("Invalid session ID")
        if not isinstance(steps, list) or not 1 <= len(steps) <= self.max_steps:
            raise ValueError("Step budget exceeded")
        trace, state, result = [], "planned", None
        tick, seen = perf_counter(), set()
        for step in steps:
            if (
                not isinstance(step, dict)
                or set(step) != {"tool", "arguments"}
                or not isinstance(step["tool"], str)
                or not isinstance(step["arguments"], dict)
            ):
                raise ValueError("Each step requires tool and arguments")
            # Bind checks, execution and the trace to the same flat fixture snapshot.
            tool, args = step["tool"], dict(step["arguments"])
            step = {"tool": tool, "arguments": args}
            signature, start = ApprovalStore.digest(step), perf_counter()
            status, error = "ok", None
            if signature in seen:
                status, error, state = "blocked", "repeated_step", "blocked"
            elif tool not in PERMISSIONS[self.role]:
                status, error, state = "blocked", "permission_denied", "blocked"
            elif tool == "simulate_schedule" and not self.approvals.consume(
                approval_token, {"session_id": session_id, **step}
            ):
                status, error, state = (
                    "blocked",
                    "human_approval_required",
                    "awaiting_approval",
                )
            else:
                state = "running"
                if (
                    set(args) != {"fixture_id"}
                    or not isinstance(args["fixture_id"], str)
                    or args["fixture_id"] not in SYNTHETIC_PROTOCOLS
                ):
                    status, error, state = (
                        "error",
                        "unknown_synthetic_fixture",
                        "failed",
                    )
                elif tool == "retrieve_protocol":
                    result = {
                        "text": SYNTHETIC_PROTOCOLS[args["fixture_id"]],
                        "source_id": args["fixture_id"],
                        "synthetic": True,
                    }
                elif tool == "request_review":
                    result = {"review_requested": True, "synthetic": True}
                else:
                    result = {"simulated_schedule": True, "synthetic": True}
            seen.add(signature)
            trace.append(
                {
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "tool": tool,
                    "arguments": args,
                    "result": result if status == "ok" else None,
                    "status": status,
                    "error": error,
                    "latency_ms": (perf_counter() - start) * 1000,
                }
            )
            if status != "ok":
                break
        if state == "running":
            state = "completed"
        return {
            "session_id": session_id,
            "agent_id": "personizer-local",
            "state": state,
            "answer": result if state == "completed" else None,
            "trace": trace,
            "latency_ms": (perf_counter() - tick) * 1000,
            "external_actions": [],
            "mode": "synthetic-only",
        }
