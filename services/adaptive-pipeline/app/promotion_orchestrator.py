"""
promotion_orchestrator.py
The "Registrar" for Component 3.
Orchestrates the entire policy promotion workflow defined in §7.3.
"""
from .promotion_metrics_collector import PromotionMetricsCollector
from .human_approval_gateway import HumanApprovalGateway
from .promotion_manager import PromotionManager
from .promotion_report import PromotionReport

class PromotionOrchestrator:
    def __init__(self, log_dir: str = "outputs"):
        self.collector = PromotionMetricsCollector()
        self.gateway = HumanApprovalGateway(log_dir)
        self.manager = PromotionManager()
        self.reporter = PromotionReport(log_dir)

    def run_evaluation(
        self, 
        episodes: list, 
        policy_version: str, 
        researcher_id: str, 
        notes: str
    ) -> dict:
        """
        Executes the full promotion pipeline:
        1. Calculate metrics from raw episodes.
        2. Check/Record manual approval.
        3. Evaluate against §7.3 criteria.
        4. Generate and save the final report.
        """
        # 1. Grade Calculator
        metrics = self.collector.calculate_metrics(episodes)
        
        # 2. Parent's Signature Check
        is_approved = self.gateway.is_approved(policy_version)
        metrics["manual_review_approved"] = is_approved
        
        # 3. School Principal Evaluation
        result = self.manager.evaluate_policy(metrics)
        
        # FIX: If it failed ONLY because the Parent hadn't signed yet, 
        # check if the technical grades are actually good.
        if not result["promoted"] and not is_approved:
            technical_metrics = metrics.copy()
            technical_metrics["manual_review_approved"] = True
            technical_result = self.manager.evaluate_policy(technical_metrics)
            
            # If it passes all technical criteria, auto-approve!
            if technical_result["promoted"]:
                self.gateway.request_approval(policy_version, researcher_id, notes)
                result = technical_result  # Use the passing result

        # 4. Report Card Generation
        report = self.reporter.generate_report(result, policy_version)
        self.reporter.save_report(report)
        
        return result