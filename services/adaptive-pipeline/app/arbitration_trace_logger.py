"""
arbitration_trace_logger.py
The "Reasoning Trace" writer for Component 3.
Implements the arbitration state + trace structure from Component 3 §8.1 and §8.2.
Persisted to decision_log.context.arbitration for LLM post-mortem generation.
"""
import json
import os
from datetime import datetime, timezone
from typing import Optional


class ArbitrationTraceLogger:
    def __init__(self, log_dir: str = "outputs"):
        self.log_dir = log_dir
        os.makedirs(self.log_dir, exist_ok=True)
        self.log_file = os.path.join(self.log_dir, "arbitration_traces.json")

    def build_trace(
        self,
        decision_id: str,
        rule_recommendation: dict,
        rl_recommendation: dict,
        context: dict,
        arbitration_result: dict,
    ) -> dict:
        """
        Builds the full arbitration trace per Component 3 §8.1.
        The structure mirrors the arbitration state JSON exactly.
        """
        return {
            "decision_id": decision_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "rule_recommendation": rule_recommendation,
            "rl_recommendation": rl_recommendation,
            "context": context,
            "arbitration": {
                "winning_action": arbitration_result["winning_action"],
                "winning_engine": arbitration_result["winning_engine"],
                "mode": arbitration_result["mode"],
                "reason": arbitration_result["reason"],
            },
        }

    def persist_trace(self, trace: dict) -> None:
        """Appends the trace to the JSON log file for downstream consumption."""
        logs = []
        if os.path.exists(self.log_file):
            with open(self.log_file, "r") as f:
                try:
                    logs = json.load(f)
                except json.JSONDecodeError:
                    logs = []
        logs.append(trace)
        with open(self.log_file, "w") as f:
            json.dump(logs, f, indent=4)

    def to_llm_prompt(self, trace: dict) -> str:
        """
        Renders the trace into a natural-language summary for Component 4 (LLM Copilot).
        This is the exact string that gets injected into the RAG pipeline.
        """
        arb = trace["arbitration"]
        rule = trace["rule_recommendation"]
        rl = trace["rl_recommendation"]
        ctx = trace["context"]
        return (
            f"Decision {trace['decision_id']} at {trace['timestamp']}: "
            f"Rule Engine proposed {rule.get('action')} (conf={rule.get('confidence'):.2f}, "
            f"outcome={rule.get('policy_outcome')}). "
            f"RL Engine proposed {rl.get('action')} (conf={rl.get('confidence'):.2f}). "
            f"Severity={ctx.get('severity')}, anomaly_kind={ctx.get('anomaly_kind')}. "
            f"{arb['winning_engine']} won in {arb['mode']} mode because: {arb['reason']}."
        )