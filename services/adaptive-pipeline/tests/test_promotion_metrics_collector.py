"""
test_promotion_metrics_collector.py
Tests to prove our Grade Calculator correctly computes promotion metrics.
"""
from app.promotion_metrics_collector import PromotionMetricsCollector

def test_calculate_metrics_with_perfect_history():
    """If the agent won every episode, win rates should be 1.0."""
    collector = PromotionMetricsCollector()
    history = [
        {"won": True, "shadow_won": True, "catastrophic": False, "max_q_value": 5.0},
        {"won": True, "shadow_won": True, "catastrophic": False, "max_q_value": 5.0}
    ]
    metrics = collector.calculate_metrics(history)
    assert metrics["offline_win_rate"] == 1.0
    assert metrics["shadow_win_rate"] == 1.0
    assert metrics["catastrophic_outcomes"] == 0
    assert metrics["q_value_variance"] == 0.0

def test_calculate_metrics_with_failures():
    """Metrics should correctly reflect a mix of wins and losses."""
    collector = PromotionMetricsCollector()
    history = [
        {"won": True, "shadow_won": False, "catastrophic": False, "max_q_value": 4.0},
        {"won": False, "shadow_won": True, "catastrophic": True, "max_q_value": 6.0}
    ]
    metrics = collector.calculate_metrics(history)
    assert metrics["offline_win_rate"] == 0.5
    assert metrics["shadow_win_rate"] == 0.5
    assert metrics["catastrophic_outcomes"] == 1
    assert metrics["q_value_variance"] == 1.0  # Variance of [4.0, 6.0] is 1.0

def test_calculate_metrics_empty_history():
    """Empty history should return safe zero-defaults."""
    collector = PromotionMetricsCollector()
    metrics = collector.calculate_metrics([])
    assert metrics["offline_win_rate"] == 0.0
    assert metrics["total_episodes"] == 0