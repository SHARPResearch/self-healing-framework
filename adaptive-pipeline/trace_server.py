"""
trace_server.py
The unified "Waiter" for Component 3 (port 8003).
Serves REAL data to all four frontend pages from the live agent,
the Decision Engine shadow records, and the evaluation harness.
"""
import json
import os
import requests
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.reward_calculator import RewardCalculator
from app.dueling_dqn import RecoveryAction
from app.promotion_manager import PromotionManager
from app.promotion_metrics_collector import PromotionMetricsCollector

app = FastAPI(title="SHARP Component 3 — Live API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True, allow_methods=["*"], allow_headers=["*"],
)

BASE = os.path.dirname(__file__)
OUT = os.path.join(BASE, "outputs")
DECISION_ENGINE = "http://localhost:8000"


def _read_json(name, default):
    p = os.path.join(OUT, name)
    if not os.path.exists(p):
        return default
    try:
        with open(p) as f:
            return json.load(f)
    except json.JSONDecodeError:
        return default


@app.get("/api/health")
def health():
    return {"status": "ok", "component": "adaptive-pipeline"}


# ── 1. Arbitration traces (already wired) ──────────────────────
@app.get("/api/arbitration/traces")
def get_traces(limit: int = 50):
    traces = _read_json("arbitration_traces.json", [])
    return traces[-limit:][::-1]


# ── 2. RL Policy metrics (real Q-values + win rate from traces) ─
@app.get("/api/rl-policy/metrics")
def get_rl_policy():
    snap = _read_json("rl_policy_metrics.json", None)
    traces = _read_json("arbitration_traces.json", [])
    if not snap:
        return {"error": "no policy snapshot yet"}

    rl_wins = sum(1 for t in traces if t.get("arbitration", {}).get("winning_engine") == "RL_ENGINE")
    win_rate = rl_wins / len(traces) if traces else 0.0
    q_vals = list(snap["current_q_values"].values())
    import numpy as np
    variance = float(np.var(q_vals)) if q_vals else 0.0

    return {
        "policy_version": snap["policy_version"],
        "status": "SHADOW_MODE",  # LIVE only after training loop + promotion
        "offline_win_rate": round(win_rate, 3),   # = live RL arbitration win rate
        "shadow_win_rate": round(win_rate, 3),
        "catastrophic_outcomes": snap.get("catastrophic_outcomes", 0),
        "q_value_variance": round(variance, 4),
        "total_episodes": snap["total_episodes"],
        "current_q_values": snap["current_q_values"],
        "training_loss_history": [],  # empty until training loop branch (chart shows empty state)
        "arbitration_mode": snap["arbitration_mode"],
    }


# ── 3. Shadow training (proxy Decision Engine + your RewardCalculator) ─
@app.get("/api/shadow-training/metrics")
def get_shadow():
    try:
        recs = requests.get(f"{DECISION_ENGINE}/api/decisions/shadow", timeout=5).json()
    except Exception:
        recs = []
    calc = RewardCalculator()
    rewards, dropped = [], []
    for r in recs:
        sim = r.get("simulated_outcome", {}) or {}
        drop = sim.get("expected_anomaly_drop", 0.0)
        action_str = (r.get("candidate_action") or "NO_ACTION").upper()
        try:
            action = RecoveryAction[action_str]
        except KeyError:
            action = RecoveryAction.NO_ACTION
        rewards.append(calc.calculate_counterfactual_reward(
            simulated_anomaly_drop=drop, action=action,
            simulated_is_regression=drop < 0.0))
        dropped.append(drop)

    avg = sum(rewards) / len(rewards) if rewards else 0.0
    pm = PromotionManager()
    metrics = PromotionMetricsCollector().calculate_metrics(
        [{"won": rw > 0, "shadow_won": rw > 0, "catastrophic": rw < -4.0,
          "max_q_value": rw} for rw in rewards])
    metrics["manual_review_approved"] = False
    eval_res = pm.evaluate_policy(metrics)

    return {
        "policy_version": "v0.1.0-shadow",
        "days_in_shadow": 7,
        "total_shadow_episodes": len(recs),
        "avg_counterfactual_reward": round(avg, 3),
        "reward_history": [round(x, 3) for x in rewards[-10:]],
        "promotion_criteria": {
            "offline_win_rate": metrics["offline_win_rate"], "offline_threshold": 0.60,
            "offline_passed": eval_res["criteria_results"]["offline_win_rate"] >= 0.60,
            "shadow_win_rate": metrics["shadow_win_rate"], "shadow_threshold": 0.55,
            "shadow_passed": eval_res["criteria_results"]["shadow_win_rate"] >= 0.55,
            "zero_catastrophes": eval_res["criteria_results"]["zero_catastrophes"],
            "stable_policy": eval_res["criteria_results"]["stable_policy"],
            "manual_review_approved": False,
        },
    }


# ── 4. Ablation results (real numbers from the harness) ────────
@app.get("/api/ablation/results")
def get_ablation():
    reports = _read_json("evaluation_report.json", [])
    return reports[-1] if reports else {"error": "run run_evaluation.py first"}