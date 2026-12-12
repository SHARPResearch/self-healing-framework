"""
promotion_report.py
The "Report Card" for Component 3.
Formats the promotion evaluation into a clean JSON structure for the dashboard and LLM Copilot.
"""
import json
import os
from datetime import datetime, timezone

class PromotionReport:
    def __init__(self, log_dir: str = "outputs"):
        self.log_dir = log_dir
        os.makedirs(self.log_dir, exist_ok=True)
        self.report_file = os.path.join(self.log_dir, "promotion_reports.json")

    def generate_report(self, evaluation_result: dict, policy_version: str) -> dict:
        """
        Creates a comprehensive report card for the RL policy evaluation.
        """
        report = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "policy_version": policy_version,
            "final_decision": evaluation_result["current_status"],
            "promoted": evaluation_result["promoted"],
            "detailed_metrics": evaluation_result["criteria_results"],
            "rejection_reasons": evaluation_result["reasons_for_rejection"]
        }
        return report

    def save_report(self, report: dict) -> None:
        """Appends the report card to the JSON log file."""
        reports = []
        if os.path.exists(self.report_file):
            with open(self.report_file, "r") as f:
                try:
                    reports = json.load(f)
                except json.JSONDecodeError:
                    reports = []
        reports.append(report)
        with open(self.report_file, "w") as f:
            json.dump(reports, f, indent=4)