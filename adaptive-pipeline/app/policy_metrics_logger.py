"""
policy_metrics_logger.py
Persists the live DQN's Q-value snapshot + episode count so the
RL Policy dashboard shows REAL inference state instead of mock data.
"""
import json
import os
from datetime import datetime, timezone


class PolicyMetricsLogger:
    def __init__(self, log_dir: str = "outputs"):
        self.log_dir = log_dir
        os.makedirs(self.log_dir, exist_ok=True)
        self.file = os.path.join(self.log_dir, "rl_policy_metrics.json")

    def log(self, policy_version: str, arbitration_mode: str,
            total_episodes: int, q_values: dict, catastrophic: int = 0):
        snapshot = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "policy_version": policy_version,
            "arbitration_mode": arbitration_mode,
            "total_episodes": total_episodes,
            "current_q_values": q_values,
            "catastrophic_outcomes": catastrophic,
        }
        with open(self.file, "w") as f:
            json.dump(snapshot, f, indent=4)