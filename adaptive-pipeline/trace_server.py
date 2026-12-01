"""
trace_server.py
The "Waiter" for Component 3.
Exposes the live arbitration traces over HTTP so the frontend can read them.
Runs on port 8003 to avoid clashing with Decision Engine (8000) and ML Backend (8002).
"""
import json
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI(title="SHARP Component 3 — Arbitration Trace Server", version="0.1.0")

# Allow the Vite dev server (localhost:5173) to call us
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

TRACE_FILE = os.path.join(os.path.dirname(__file__), "outputs", "arbitration_traces.json")


class TraceRecord(BaseModel):
    decision_id: str
    timestamp: str
    rule_recommendation: dict
    rl_recommendation: dict
    context: dict
    arbitration: dict


@app.get("/api/arbitration/traces", response_model=list[TraceRecord])
def get_traces(limit: int = 50):
    """Return the most recent arbitration traces for the frontend."""
    if not os.path.exists(TRACE_FILE):
        return []
    with open(TRACE_FILE, "r") as f:
        try:
            traces = json.load(f)
        except json.JSONDecodeError:
            return []
    # Newest first, capped at `limit`
    return traces[-limit:][::-1]


@app.get("/api/health")
def health():
    return {"status": "ok", "component": "adaptive-pipeline-trace-server"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8003)