"""
test_hybrid_arbitration.py
Tests to prove Traffic Cop correctly enforces the Decision Policy Matrix.
"""
from app.hybrid_arbitration import HybridArbitrator, PolicyOutcome, SeverityLevel

def test_arbitration_safety_veto():
    """RL cannot override a BLOCK or HUMAN_LOOP from the Rule Engine."""
    arbitrator = HybridArbitrator()
    result = arbitrator.decide(
        rule_action="RESTART_POD", rule_confidence=0.9, rule_outcome=PolicyOutcome.BLOCK,
        rl_action="SCALE_UP", rl_confidence=0.95, severity=SeverityLevel.MEDIUM
    )
    assert result["winning_engine"] == "RULE_ENGINE"
    assert "Safety veto" in result["reason"]

def test_arbitration_high_severity_goes_to_rule():
    """High severity scenarios must always use the deterministic Rule Engine."""
    arbitrator = HybridArbitrator()
    result = arbitrator.decide(
        rule_action="RESTART_POD", rule_confidence=0.9, rule_outcome=PolicyOutcome.AUTO_EXECUTE,
        rl_action="SCALE_UP", rl_confidence=0.95, severity=SeverityLevel.HIGH
    )
    assert result["winning_engine"] == "RULE_ENGINE"
    assert "Time-critical" in result["reason"]

def test_arbitration_rl_wins_on_medium_severity():
    """RL Engine should win on Medium severity if both are confident."""
    arbitrator = HybridArbitrator()
    result = arbitrator.decide(
        rule_action="RESTART_POD", rule_confidence=0.8, rule_outcome=PolicyOutcome.AUTO_EXECUTE,
        rl_action="SCALE_UP", rl_confidence=0.85, severity=SeverityLevel.MEDIUM
    )
    assert result["winning_engine"] == "RL_ENGINE"
    assert "Adaptive signal" in result["reason"]

def test_arbitration_rl_uncertainty_fallback():
    """If RL confidence is low, it must fall back to the Rule Engine."""
    arbitrator = HybridArbitrator()
    result = arbitrator.decide(
        rule_action="RESTART_POD", rule_confidence=0.8, rule_outcome=PolicyOutcome.AUTO_EXECUTE,
        rl_action="SCALE_UP", rl_confidence=0.40, severity=SeverityLevel.MEDIUM
    )
    assert result["winning_engine"] == "RULE_ENGINE"
    assert "RL uncertain" in result["reason"]


from app.hybrid_arbitration import ArbitrationMode

def test_rule_only_mode_never_uses_rl():
    """In rule_only mode, RL must NEVER win, even with high confidence."""
    arb = HybridArbitrator(mode=ArbitrationMode.RULE_ONLY)
    result = arb.decide(
        rule_action="RESTART_POD", rule_confidence=0.5, rule_outcome=PolicyOutcome.AUTO_EXECUTE,
        rl_action="SCALE_UP", rl_confidence=0.99, severity=SeverityLevel.MEDIUM
    )
    assert result["winning_engine"] == "RULE_ENGINE"
    assert result["mode"] == "rule_only"

def test_rl_preferred_mode_wins_unless_blocked():
    """In rl_preferred mode, RL wins unless rule returns BLOCK or HUMAN_LOOP."""
    arb = HybridArbitrator(mode=ArbitrationMode.RL_PREFERRED)
    
    # RL should win on normal AUTO_EXECUTE
    result = arb.decide(
        rule_action="RESTART_POD", rule_confidence=0.9, rule_outcome=PolicyOutcome.AUTO_EXECUTE,
        rl_action="SCALE_UP", rl_confidence=0.7, severity=SeverityLevel.HIGH
    )
    assert result["winning_engine"] == "RL_ENGINE"
    assert result["mode"] == "rl_preferred"
    
    # But rule MUST win on BLOCK (safety veto is absolute)
    result_blocked = arb.decide(
        rule_action="RESTART_POD", rule_confidence=0.9, rule_outcome=PolicyOutcome.BLOCK,
        rl_action="SCALE_UP", rl_confidence=0.99, severity=SeverityLevel.LOW
    )
    assert result_blocked["winning_engine"] == "RULE_ENGINE"
    assert "safety veto" in result_blocked["reason"]

def test_rule_preferred_mode_falls_to_rl_only_when_rule_very_uncertain():
    """In rule_preferred mode, RL only wins when rule confidence < 0.50."""
    arb = HybridArbitrator(mode=ArbitrationMode.RULE_PREFERRED)
    
    # Rule is confident -> rule wins
    result = arb.decide(
        rule_action="RESTART_POD", rule_confidence=0.7, rule_outcome=PolicyOutcome.AUTO_EXECUTE,
        rl_action="SCALE_UP", rl_confidence=0.9, severity=SeverityLevel.MEDIUM
    )
    assert result["winning_engine"] == "RULE_ENGINE"
    
    # Rule is very uncertain -> RL takes over
    result_rl = arb.decide(
        rule_action="RESTART_POD", rule_confidence=0.3, rule_outcome=PolicyOutcome.AUTO_EXECUTE,
        rl_action="SCALE_UP", rl_confidence=0.9, severity=SeverityLevel.MEDIUM
    )
    assert result_rl["winning_engine"] == "RL_ENGINE"
    assert result_rl["mode"] == "rule_preferred"