from fastapi import FastAPI
from pydantic import BaseModel, ConfigDict, Field

from .runtime import SKILLS, Runtime

app = FastAPI(title="Personizer")


@app.get("/health")
def health():
    return {"status": "ok", "mode": "skill-sandbox"}


class WorkflowRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    fixture_id: str = Field(pattern=r"^fixture-00[12]$")
    session_id: str = Field(min_length=1, max_length=80)


@app.get("/skills")
def skills():
    return {"skills": SKILLS, "mode": "synthetic-only"}


@app.post("/workflows/protocol-review")
def review(request: WorkflowRequest):
    steps = [
        {"tool": tool, "arguments": {"fixture_id": request.fixture_id}}
        for tool in SKILLS["protocol-review"]
    ]
    return Runtime().run(steps, request.session_id)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
