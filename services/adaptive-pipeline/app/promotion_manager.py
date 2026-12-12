"""
promotion_manager.py
The "School Principal" for Component 3.
Evaluates whether the RL agent has met the 5 strict criteria to graduate 
from Shadow Mode to Live Production, per Component 3 §7.3.
"""
from typing import Dict, Any

class PromotionManager:
    # Thresholds defined in Component 3 §7.3 and §11 (Configuration)
    OFFLINE_WIN_RATE_THRESHOLD = 0.60
    SHADOW_WIN_RATE_THRESHOLD = 0.55
    MAX_Q_VALUE_VARIANCE = 0.10  # Stability check threshold

    def evaluate_policy(self, metrics: Dict[str, Any]) -> Dict[str, Any]:
        """
        Checks the 5 promotion criteria.
        Returns a dictionary with the decision and detailed reasoning.
        """
        reasons = []
        passed = True

        # 1. Offline Win Rate >= 60%
        if metrics.get("offline_win_rate", 0.0) < self.OFFLINE_WIN_RATE_THRESHOLD:
            passed = False
            reasons.append(f"Offline win rate {metrics.get('offline_win_rate')} < {self.OFFLINE_WIN_RATE_THRESHOLD}")

        # 2. Shadow Win Rate >= 55% over 7 days
        if metrics.get("shadow_win_rate", 0.0) < self.SHADOW_WIN_RATE_THRESHOLD:
            passed = False
            reasons.append(f"Shadow win rate {metrics.get('shadow_win_rate')} < {self.SHADOW_WIN_RATE_THRESHOLD}")

        # 3. Zero catastrophic outcomes
        if metrics.get("catastrophic_outcomes", 1) > 0:
            passed = False
            reasons.append(f"Found {metrics.get('catastrophic_outcomes')} catastrophic outcomes (Must be 0)")

        # 4. Stability check (Q-value variance)
        if metrics.get("q_value_variance", 1.0) > self.MAX_Q_VALUE_VARIANCE:
            passed = False
            reasons.append(f"Policy unstable: Q-value variance {metrics.get('q_value_variance')} > {self.MAX_Q_VALUE_VARIANCE}")

        # 5. Manual review approved
        if not metrics.get("manual_review_approved", False):
            passed = False
            reasons.append("Manual review not yet approved by research team")

        return {
            "promoted": passed,
            "current_status": "LIVE" if passed else "SHADOW_MODE",
            "criteria_results": {
                "offline_win_rate": metrics.get("offline_win_rate"),
                "shadow_win_rate": metrics.get("shadow_win_rate"),
                "zero_catastrophes": metrics.get("catastrophic_outcomes", 1) == 0,
                "stable_policy": metrics.get("q_value_variance", 1.0) <= self.MAX_Q_VALUE_VARIANCE,
                "manual_review": metrics.get("manual_review_approved", False)
            },
            "reasons_for_rejection": reasons if not passed else ["All criteria met"]
        }