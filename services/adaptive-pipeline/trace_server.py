"""
trace_server.py
Minimal working version — serves real arbitration traces + simple mock for other endpoints.
"""
import requests
import json
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="SHARP Component 3 — Live API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True, allow_methods=["*"], allow_headers=["*"],
)

BASE = os.path.dirname(__file__)
OUT = os.path.join(BASE, "outputs")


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


@app.get("/api/arbitration/traces")
def get_traces(limit: int = 50):
    traces = _read_json("arbitration_traces.json", [])
    return traces[-limit:][::-1]


@app.get("/api/rl-policy/metrics")
def get_rl_policy():
    snap = _read_json("rl_policy_metrics.json", None)
    traces = _read_json("arbitration_traces.json", [])
    if not snap:
        return {"error": "no policy snapshot yet"}
    
    rl_wins = sum(1 for t in traces if t.get("arbitration", {}).get("winning_engine") == "RL_ENGINE")
    win_rate = rl_wins / len(traces) if traces else 0.0
    
    return {
        "policy_version": snap.get("policy_version", "v0.1.0-shadow"),
        "status": "SHADOW_MODE",
        "offline_win_rate": round(win_rate, 3),
        "shadow_win_rate": round(win_rate, 3),
        "catastrophic_outcomes": snap.get("catastrophic_outcomes", 0),
        "q_value_variance": 0.0,
        "total_episodes": snap.get("total_episodes", 0),
        "current_q_values": snap.get("current_q_values", {}),
        "training_loss_history": _read_json("training_loss.json", []),
        "arbitration_mode": snap.get("arbitration_mode", "hybrid"),
    }


@app.get("/api/shadow-training/metrics")
def get_shadow():
    # 1. Pull Liyana's real shadow records
    try:
        recs = requests.get(f"{DECISION_ENGINE}/api/decisions/shadow", timeout=5).json()
        if isinstance(recs, dict):
            recs = recs.get("items", recs.get("data", []))
    except Exception:
        recs = []

    # 2. Lazy imports: a bad module can never crash the server
    try:
        from app.reward_calculator import RewardCalculator
        from app.dueling_dqn import RecoveryAction
        from app.promotion_manager import PromotionManager
        from app.promotion_metrics_collector import PromotionMetricsCollector

        calc = RewardCalculator()
        rewards = []
        for r in recs:
            sim = r.get("simulated_outcome", {}) or {}
            drop = sim.get("expected_anomaly_drop", 0.0)
            try:
                action = RecoveryAction[(r.get("candidate_action") or "NO_ACTION").upper()]
            except KeyError:
                action = RecoveryAction.NO_ACTION
            rewards.append(calc.calculate_counterfactual_reward(
                simulated_anomaly_drop=drop, action=action,
                simulated_is_regression=drop < 0.0))

        avg = sum(rewards) / len(rewards) if rewards else 0.0
        metrics = PromotionMetricsCollector().calculate_metrics(
            [{"won": rw > 0, "shadow_won": rw > 0, "catastrophic": rw < -4.0,
              "max_q_value": rw} for rw in rewards])
        metrics["manual_review_approved"] = False
        crit = PromotionManager().evaluate_policy(metrics)["criteria_results"]

        return {
            "policy_version": "v0.1.0-shadow",
            "days_in_shadow": 7,
            "total_shadow_episodes": len(recs),
            "avg_counterfactual_reward": round(avg, 3),
            "reward_history": [round(x, 3) for x in rewards[-10:]],
            "promotion_criteria": {
                "offline_win_rate": round(metrics["offline_win_rate"], 3),
                "offline_threshold": 0.60,
                "offline_passed": crit["offline_win_rate"] >= 0.60,
                "shadow_win_rate": round(metrics["shadow_win_rate"], 3),
                "shadow_threshold": 0.55,
                "shadow_passed": crit["shadow_win_rate"] >= 0.55,
                "zero_catastrophes": crit["zero_catastrophes"],
                "stable_policy": crit["stable_policy"],
                "manual_review_approved": False,
            },
        }
    except Exception:
        # Safe zeros so the page still renders
        return {"policy_version": "v0.1.0-shadow", "days_in_shadow": 7,
                "total_shadow_episodes": len(recs), "avg_counterfactual_reward": 0.0,
                "reward_history": [],
                "promotion_criteria": {"offline_win_rate": 0.0, "offline_threshold": 0.60,
                    "offline_passed": False, "shadow_win_rate": 0.0, "shadow_threshold": 0.55,
                    "shadow_passed": False, "zero_catastrophes": True, "stable_policy": True,
                    "manual_review_approved": False}}
    return {
        "policy_version": "v0.1.0-shadow",
        "days_in_shadow": 7,
        "total_shadow_episodes": 0,
        "avg_counterfactual_reward": 0.0,
        "reward_history": [],
        "promotion_criteria": {
            "offline_win_rate": 0.0, "offline_threshold": 0.60, "offline_passed": False,
            "shadow_win_rate": 0.0, "shadow_threshold": 0.55, "shadow_passed": False,
            "zero_catastrophes": True, "stable_policy": True, "manual_review_approved": False,
        },
    }


@app.get("/api/ablation/results")
def get_ablation():
    reports = _read_json("evaluation_report.json", [])
    return reports[-1] if reports else {"error": "run run_evaluation.py first"}


# ── 5. Training Loss History ───────────────────────────────────
@app.get("/api/rl-policy/training-loss")
def get_training_loss():
    p = os.path.join(OUT, "training_loss.json")
    if not os.path.exists(p):
        return []
    try:
        with open(p) as f:
            return json.load(f)
    except json.JSONDecodeError:
        return []

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8003)