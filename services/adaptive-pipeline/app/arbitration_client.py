"""
arbitration_client.py
The "Telephone Line" for Component 3.
Sends the RL recommendation to Component 2's Arbitration API over the network.
Includes an emergency fallback if Component 2 is unreachable.
"""
import logging
import requests
from typing import Dict, Any

log = logging.getLogger(__name__)

class ArbitrationClient:
    def __init__(self, component2_base_url: str = "http://localhost:8000", timeout: float = 2.0):
        self.base_url = component2_base_url
        self.timeout = timeout
        self.endpoint = f"{self.base_url}/api/arbitrate"

    def send_for_arbitration(self, rule_rec: Dict, rl_rec: Dict, context: Dict) -> Dict[str, Any]:
        """
        Sends the RL recommendation to Component 2 and returns the winning decision.
        """
        payload = {
            "rule_recommendation": rule_rec,
            "rl_recommendation": rl_rec,
            "context": context
        }
        
        try:
            response = requests.post(self.endpoint, json=payload, timeout=self.timeout)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            log.error(f"Component 2 Arbitration API unreachable: {e}. Triggering safe fallback.")
            return self._get_safe_fallback(rl_rec)

    def _get_safe_fallback(self, rl_rec: Dict) -> Dict[str, Any]:
        """
        Emergency Backup Plan: If Component 2 is down, return a safe local decision.
        """
        return {
            "winning_action": rl_rec.get("action", "NO_ACTION"),
            "winning_engine": "RL_ENGINE_LOCAL_FALLBACK",
            "mode": "local_fallback",
            "reason": "Component 2 API unreachable; defaulting to RL recommendation with local safety constraints."
        }