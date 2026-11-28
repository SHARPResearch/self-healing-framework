"""
test_statistical_analyzer.py
Tests to prove our Statistician correctly calculates statistical significance.
"""
from app.statistical_analyzer import StatisticalAnalyzer

def test_analyzer_detects_significant_improvement():
    """If RL is consistently faster, the p-value should be < 0.05."""
    analyzer = StatisticalAnalyzer()
    
    # Rule engine is consistently slow (around 60s)
    baseline = [60.0, 62.0, 58.0, 61.0, 59.0, 63.0, 60.0, 57.0, 61.0, 60.0] * 5
    # RL engine is consistently fast (around 30s)
    adaptive = [30.0, 32.0, 28.0, 31.0, 29.0, 33.0, 30.0, 27.0, 31.0, 30.0] * 5
    
    result = analyzer.compare_mttr(baseline, adaptive)
    
    assert result["is_significant"] is True
    assert result["p_value"] < 0.05
    assert result["improvement_percentage"] > 40.0 # RL is ~50% faster

def test_analyzer_detects_no_significant_difference():
    """If both engines perform identically, the p-value should be > 0.05."""
    analyzer = StatisticalAnalyzer()
    
    # Both engines have the exact same performance with random noise
    baseline = [50.0, 51.0, 49.0, 52.0, 48.0, 50.0, 51.0, 49.0, 52.0, 48.0] * 5
    adaptive = [50.1, 50.9, 49.1, 52.1, 47.9, 50.2, 51.1, 48.9, 51.9, 48.1] * 5
    
    result = analyzer.compare_mttr(baseline, adaptive)
    
    assert result["is_significant"] is False
    assert result["p_value"] > 0.05

def test_analyzer_handles_empty_lists():
    """The analyzer should return an error for empty lists."""
    analyzer = StatisticalAnalyzer()
    result = analyzer.compare_mttr([], [])
    assert "error" in result