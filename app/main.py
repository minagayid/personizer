from fastapi import FastAPI

app = FastAPI(title="Personizer")

@app.get("/health")
def health():
    return {"status": "ok", "mode": "skill-sandbox"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
