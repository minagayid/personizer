# Personizer

[Run a workflow](#run) · [Inspect execution rules](#runtime-contract) · [Verify the runtime](#verify)

A bounded local skill runtime for synthetic protocol-review workflows. FastAPI exposes a health check, a fixed skill registry, and `/workflows/protocol-review`. The runtime executes an explicit plan, records each tool decision, and stops on invalid arguments, repeated steps or permission failures.

![Personizer quick reference showing how to trace a review decision](docs/previews/quick-reference.jpg)

*Quick reference · Save [the interactive guide](docs/previews/guide.html) and open it locally to copy the example. Follow the setup steps below first.*

## Follow a review decision

```mermaid
flowchart LR
    A["Fixture 001"] --> B["Skill plan"] --> C["Decision trace"]
    B --> D["Approval boundary"]
    style A fill:#16324f,stroke:#16324f,color:#fff
    style C fill:#d1fae5,stroke:#0f766e,color:#134e4a
```

Use `fixture-001` with `demo-001` in the API explorer below. Find the last tool decision in the JSON response and compare it with the final state. A request for approval means the workflow paused.

## Run

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -e ".[dev]"
make run
```

At `http://127.0.0.1:8000/docs`, submit `{"fixture_id":"fixture-001","session_id":"demo-001"}` to the review workflow. Export the response as a JSON trace. The API fixes the analyst role; callers cannot select a privileged role or issue approvals.

## Runtime contract

- States: planned, running, completed, awaiting_approval, blocked, failed.
- Two synthetic fixture protocols; no patient records or external actions.
- Analyst and operator allowlists, a maximum step budget, and duplicate-step detection.
- A scheduling *simulation* requires a single-use approval bound to the exact session, tool and arguments. `ApprovalStore.issue` is a trusted local human seam, not an exposed web endpoint or a production identity service.
- Trace fields include timestamp, tool, arguments, result, status, error and latency. The runtime is deterministic; no LLM planner, dynamic skill creation or arbitrary code executor is implemented.

An operator who presents a token for a different session or fixture must request fresh approval. The first scheduling attempt consumes the token even when it mismatches. This guarantee applies within one shared in-memory store. Only a completed workflow returns an answer. Earlier successful steps remain visible in the trace when a later step stops the workflow.

## Verify

```sh
make test
make lint
```

Tests cover permissions, privilege escalation attempts, exact approval binding and reuse, repeated steps, invalid fixtures and API trace export. The related [agent-eval-lab](https://github.com/minagayid/agent-eval-lab) provides a separate trace-scoring contract. See its integration report for the local adapter checks.

## Next evidence gates

Authenticated human review, durable workflow state in NovaDB, and real-model predictions require separate integration and evaluation. Do not describe the synthetic workflow as deployed clinical automation.

See [LICENSE](LICENSE).
