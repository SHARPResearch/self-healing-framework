"""
test_arbitration_trace_logger.py
Tests to prove the arbitration trace matches Component 3 §8.1 structure.
"""
import os
import json
from app.arbitration_trace_logger import ArbitrationTraceLogger


def test_build_trace_contains_all_required_fields():
    """The trace must include rule_recommendation, rl_recommendation, context, arbitration."""
    logger = ArbitrationTraceLogger(log_dir="test_outputs")
    trace = logger.build_trace(
        decision_id="DEC-TEST-001",
        rule_recommendation={"action": "RESTART_POD", "confidence": 0.82, "policy_outcome": "SHADOW_MODE"},
        rl_recommendation={"action": "SCALE_UP", "confidence": 0.71, "q_values": {"SCALE_UP": 3.2}},
        context={"severity": "MEDIUM", "anomaly_kind": "ISOLATED", "risk": "MEDIUM"},
        arbitration_result={
            "winning_action": "SCALE_UP",
            "winning_engine": "RL_ENGINE",
            "mode": "hybrid",
            "reason": "Adaptive signal: Severity is MEDIUM and RL is confident",
        },
    )
    assert trace["decision_id"] == "DEC-TEST-001"
    assert "rule_recommendation" in trace
    assert "rl_recommendation" in trace
    assert "context" in trace
    assert trace["arbitration"]["winning_engine"] == "RL_ENGINE"


def test_persist_trace_writes_json_file():
    """The logger must write a valid JSON array to disk."""
    logger = ArbitrationTraceLogger(log_dir="test_outputs")
    trace = logger.build_trace(
        decision_id="DEC-TEST-002",
        rule_recommendation={"action": "NO_ACTION", "confidence": 0.9, "policy_outcome": "AUTO_EXECUTE"},
        rl_recommendation={"action": "NO_ACTION", "confidence": 0.5, "q_values": {}},
        context={"severity": "LOW", "anomaly_kind": "ISOLATED", "risk": "LOW"},
        arbitration_result={
            "winning_action": "NO_ACTION", "winning_engine": "RULE_ENGINE",
            "mode": "hybrid", "reason": "Default fallback to Rule Engine",
        },
    )
    logger.persist_trace(trace)
    assert os.path.exists("test_outputs/arbitration_traces.json")
    with open("test_outputs/arbitration_traces.json") as f:
        data = json.load(f)
    assert len(data) >= 1

    # Cleanup
    os.remove("test_outputs/arbitration_traces.json")
    os.rmdir("test_outputs")


def test_to_llm_prompt_is_human_readable():
    """The LLM prompt must contain the winning engine and the reason (for Component 4)."""
    logger = ArbitrationTraceLogger(log_dir="test_outputs")
    trace = logger.build_trace(
        decision_id="DEC-TEST-003",
        rule_recommendation={"action": "RESTART_POD", "confidence": 0.9, "policy_outcome": "AUTO_EXECUTE"},
        rl_recommendation={"action": "SCALE_UP", "confidence": 0.85, "q_values": {}},
        context={"severity": "HIGH", "anomaly_kind": "CASCADING", "risk": "HIGH"},
        arbitration_result={
            "winning_action": "RESTART_POD", "winning_engine": "RULE_ENGINE",
            "mode": "hybrid", "reason": "Time-critical: Severity is HIGH",
        },
    )
    prompt = logger.to_llm_prompt(trace)
    assert "RULE_ENGINE" in prompt
    assert "Time-critical" in prompt
    assert "DEC-TEST-003" in prompt