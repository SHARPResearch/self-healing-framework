"""
test_human_approval_gateway.py
Tests to prove the Approval Gateway correctly records and checks manual sign-offs.
"""
import os
from app.human_approval_gateway import HumanApprovalGateway

def test_approval_and_rejection_workflow():
    """The gateway should record approvals and rejections to disk."""
    gateway = HumanApprovalGateway(log_dir="test_outputs")
    
    # Approve v1.0
    gateway.request_approval("v1.0", "IT23264670", "Metrics look stable.")
    assert gateway.is_approved("v1.0") is True
    
    # Reject v1.1
    gateway.request_rejection("v1.1", "IT23264670", "Q-value variance too high.")
    assert gateway.is_approved("v1.1") is False
    
    # Cleanup
    os.remove("test_outputs/approval_logs.json")
    os.rmdir("test_outputs")

def test_is_approved_returns_false_for_unknown_version():
    """Checking an unapproved version should return False."""
    gateway = HumanApprovalGateway(log_dir="test_outputs")
    assert gateway.is_approved("v9.9.9") is False
    if os.path.exists("test_outputs/approval_logs.json"):
        os.remove("test_outputs/approval_logs.json")
        os.rmdir("test_outputs")