from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"

app = FastAPI(
    title="Project Management MVP Backend",
    version="0.1.0",
    description="FastAPI service that will serve static assets and later the Kanban APIs/AI features.",
)

@app.get("/hello")
async def hello():
    """Simple API route to verify the service is running."""
    return {"message": "Hello from the Project Management backend"}


app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="frontend")
