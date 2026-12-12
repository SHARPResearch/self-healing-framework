"""
promotion_metrics_collector.py
The "Grade Calculator" for Component 3.
Analyzes historical episodes to compute the metrics required for policy promotion (§7.3).
"""
import numpy as np
from typing import List, Dict, Any

class PromotionMetricsCollector:
    def calculate_metrics(self, historical_episodes: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Takes a list of past episode results and computes the 5 promotion metrics.
        An episode dict should contain: 'won', 'shadow_won', 'catastrophic', 'max_q_value'.
        """
        if not historical_episodes:
            return {
                "offline_win_rate": 0.0,
                "shadow_win_rate": 0.0,
                "catastrophic_outcomes": 0,
                "q_value_variance": 0.0,
                "total_episodes": 0
            }

        total = len(historical_episodes)
        
        # 1. Offline Win Rate
        offline_wins = sum(1 for ep in historical_episodes if ep.get("won", False))
        offline_win_rate = offline_wins / total

        # 2. Shadow Win Rate
        shadow_wins = sum(1 for ep in historical_episodes if ep.get("shadow_won", False))
        shadow_win_rate = shadow_wins / total

        # 3. Catastrophic Outcomes
        catastrophic_outcomes = sum(1 for ep in historical_episodes if ep.get("catastrophic", False))

        # 4. Q-Value Variance (Stability Check)
        q_values = [ep.get("max_q_value", 0.0) for ep in historical_episodes]
        q_value_variance = float(np.var(q_values))

        return {
            "offline_win_rate": float(offline_win_rate),
            "shadow_win_rate": float(shadow_win_rate),
            "catastrophic_outcomes": int(catastrophic_outcomes),
            "q_value_variance": q_value_variance,
            "total_episodes": total
        }