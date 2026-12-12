"""
human_approval_gateway.py
The "Parent's Signature" for Component 3.
Handles the manual review and approval process required for policy promotion (§7.3).
"""
import json
import os
from datetime import datetime, timezone

class HumanApprovalGateway:
    def __init__(self, log_dir: str = "outputs"):
        self.log_dir = log_dir
        os.makedirs(self.log_dir, exist_ok=True)
        self.approval_log_file = os.path.join(self.log_dir, "approval_logs.json")

    def request_approval(self, policy_version: str, researcher_id: str, notes: str) -> dict:
        """
        Records a manual approval decision for a specific policy version.
        Returns the approval record.
        """
        record = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "policy_version": policy_version,
            "researcher_id": researcher_id,
            "status": "APPROVED",
            "notes": notes
        }
        self._save_record(record)
        return record

    def request_rejection(self, policy_version: str, researcher_id: str, notes: str) -> dict:
        """Records a manual rejection."""
        record = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "policy_version": policy_version,
            "researcher_id": researcher_id,
            "status": "REJECTED",
            "notes": notes
        }
        self._save_record(record)
        return record

    def _save_record(self, record: dict) -> None:
        records = []
        if os.path.exists(self.approval_log_file):
            with open(self.approval_log_file, "r") as f:
                try:
                    records = json.load(f)
                except json.JSONDecodeError:
                    records = []
        records.append(record)
        with open(self.approval_log_file, "w") as f:
            json.dump(records, f, indent=4)

    def is_approved(self, policy_version: str) -> bool:
        """Checks if a specific policy version has been approved."""
        if not os.path.exists(self.approval_log_file):
            return False
        with open(self.approval_log_file, "r") as f:
            records = json.load(f)
        for r in records:
            if r["policy_version"] == policy_version and r["status"] == "APPROVED":
                return True
        return False