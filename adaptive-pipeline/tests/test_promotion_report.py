"""
test_promotion_report.py
Tests to prove our Report Card correctly formats and saves the evaluation data.
"""
import os
import json
from app.promotion_report import PromotionReport

def test_report_generation_and_persistence():
    """The report should generate a valid JSON structure and save it to disk."""
    reporter = PromotionReport(log_dir="test_outputs")
    
    mock_evaluation = {
        "current_status": "SHADOW_MODE",
        "promoted": False,
        "criteria_results": {"offline_win_rate": 0.5, "shadow_win_rate": 0.4},
        "reasons_for_rejection": ["Shadow win rate too low"]
    }
    
    report = reporter.generate_report(mock_evaluation, "v1.0.0")
    assert report["policy_version"] == "v1.0.0"
    assert report["promoted"] is False
    
    reporter.save_report(report)
    assert os.path.exists("test_outputs/promotion_reports.json")
    
    with open("test_outputs/promotion_reports.json") as f:
        data = json.load(f)
    assert len(data) == 1

    # Cleanup
    os.remove("test_outputs/promotion_reports.json")
    os.rmdir("test_outputs")