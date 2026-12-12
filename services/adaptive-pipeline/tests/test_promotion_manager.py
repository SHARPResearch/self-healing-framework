"""
test_promotion_manager.py
Tests to prove our School Principal correctly enforces the 5 graduation criteria.
"""
from app.promotion_manager import PromotionManager

def test_policy_passes_all_criteria():
    """If all 5 criteria are met, the policy must be promoted to LIVE."""
    manager = PromotionManager()
    metrics = {
        "offline_win_rate": 0.65,
        "shadow_win_rate": 0.60,
        "catastrophic_outcomes": 0,
        "q_value_variance": 0.05,
        "manual_review_approved": True
    }
    result = manager.evaluate_policy(metrics)
    assert result["promoted"] is True
    assert result["current_status"] == "LIVE"

def test_policy_fails_on_catastrophic_outcome():
    """Even if win rates are high, a single catastrophic outcome must block promotion."""
    manager = PromotionManager()
    metrics = {
        "offline_win_rate": 0.80,
        "shadow_win_rate": 0.70,
        "catastrophic_outcomes": 1, # FAIL
        "q_value_variance": 0.01,
        "manual_review_approved": True
    }
    result = manager.evaluate_policy(metrics)
    assert result["promoted"] is False
    assert "catastrophic outcomes" in result["reasons_for_rejection"][0]

def test_policy_fails_on_low_shadow_win_rate():
    """If shadow win rate is below 55%, the policy must stay in Shadow Mode."""
    manager = PromotionManager()
    metrics = {
        "offline_win_rate": 0.70,
        "shadow_win_rate": 0.40, # FAIL
        "catastrophic_outcomes": 0,
        "q_value_variance": 0.01,
        "manual_review_approved": True
    }
    result = manager.evaluate_policy(metrics)
    assert result["promoted"] is False
    assert result["current_status"] == "SHADOW_MODE"