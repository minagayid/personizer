# Personizer

Personizer is a **minimal local FastAPI service scaffold** for a dynamic skill-acquisition agent. The current implementation deliberately exposes a deterministic health endpoint only; it does not browse the web, create skills, or contact external services. Those capabilities must be added with explicit security and consent boundaries.

## Local quick start

Personizer requires **Python 3.10 or later**. From a fresh clone, create and activate a virtual environment, then install the project with its development dependencies.

```bash
python3 -m venv .venv
source .venv/bin/activate             # Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
make install                          # equivalent: python -m pip install -e ".[dev]"
make run
```

Open <http://127.0.0.1:8000/docs> for the interactive API documentation. In a separate terminal, verify the service without relying on any external dependency:

```bash
curl http://127.0.0.1:8000/health
# {"status":"ok","mode":"skill-sandbox"}
```

## Validation

```bash
make test
make lint
```

The test suite verifies the health endpoint using FastAPI's in-process test client. It makes no network calls.

## Container run

```bash
docker build -f docker/Dockerfile -t personizer:local .
docker run --rm -p 8000:8000 personizer:local
```

## Scope and safety

The repository is a local-first scaffold. It has no configured browser automation, credentials, background execution, or generated-skill runtime. Do not treat the health endpoint as evidence that such capabilities are implemented.

## License

See [LICENSE](LICENSE).
