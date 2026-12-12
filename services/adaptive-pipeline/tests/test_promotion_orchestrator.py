"""
test_promotion_orchestrator.py
Tests to prove the Registrar correctly orchestrates the entire promotion workflow.
"""
import os
from app.promotion_orchestrator import PromotionOrchestrator

def test_orchestrator_full_workflow():
    """The orchestrator should calculate metrics, approve, and generate a report."""
    orchestrator = PromotionOrchestrator(log_dir="test_outputs")
    
    # Perfect history
    episodes = [
        {"won": True, "shadow_won": True, "catastrophic": False, "max_q_value": 5.0},
        {"won": True, "shadow_won": True, "catastrophic": False, "max_q_value": 5.0}
    ]
    
    result = orchestrator.run_evaluation(episodes, "v2.0.0", "IT23264670", "Perfect metrics.")
    
    assert result["promoted"] is True
    assert result["current_status"] == "LIVE"
    assert os.path.exists("test_outputs/promotion_reports.json")
    assert os.path.exists("test_outputs/approval_logs.json")

    # Cleanup
    os.remove("test_outputs/promotion_reports.json")
    os.remove("test_outputs/approval_logs.json")
    os.rmdir("test_outputs")

def test_orchestrator_blocks_on_bad_metrics():
    """The orchestrator should not approve a policy with catastrophic outcomes."""
    orchestrator = PromotionOrchestrator(log_dir="test_outputs")
    
    episodes = [{"won": False, "shadow_won": False, "catastrophic": True, "max_q_value": 1.0}]
    
    result = orchestrator.run_evaluation(episodes, "v2.1.0", "IT23264670", "Bad metrics.")
    
    assert result["promoted"] is False
    assert result["current_status"] == "SHADOW_MODE"
    
    # Cleanup if files were created
    if os.path.exists("test_outputs/promotion_reports.json"):
        os.remove("test_outputs/promotion_reports.json")
    if os.path.exists("test_outputs/approval_logs.json"):
        os.remove("test_outputs/approval_logs.json")
    if os.path.exists("test_outputs"):
        os.rmdir("test_outputs")