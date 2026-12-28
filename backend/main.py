import os

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config.langsmith import configure_langsmith
from routes.calls import router as calls_router
from routes.schedule import router as schedule_router
from routes.graph import router as graph_router

load_dotenv()
configure_langsmith()

allowed_origins = [
    origin.strip()
    for origin in os.getenv("FRONTEND_URL", "http://localhost:3000").split(",")
    if origin.strip()
]

app = FastAPI(title="Voice AI Agent Backend", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "voice-ai-agent-backend"}


app.include_router(calls_router, prefix="/api/calls", tags=["calls"])
app.include_router(schedule_router, prefix="/api/schedule", tags=["schedule"])
app.include_router(graph_router, prefix="/api/graph", tags=["graph"])

