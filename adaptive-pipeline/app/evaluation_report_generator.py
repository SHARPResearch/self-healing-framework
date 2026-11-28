"""
evaluation_report_generator.py
The "Research Paper Writer" for Component 3.
Formats ablation study results and statistical tests into clean JSON/Markdown for the thesis.
"""
import json
import os
from datetime import datetime, timezone
from typing import Dict, Any, List


class EvaluationReportGenerator:
    def __init__(self, log_dir: str = "outputs"):
        self.log_dir = log_dir
        os.makedirs(self.log_dir, exist_ok=True)
        self.report_file = os.path.join(self.log_dir, "evaluation_report.json")

    def generate_report(
        self,
        ablation_results: Dict[str, Dict[str, float]],
        statistical_results: Dict[str, Any],
        hypothesis: str = "H4"
    ) -> Dict[str, Any]:
        """
        Creates a comprehensive evaluation report combining ablation metrics and statistical tests.
        """
        report = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "hypothesis_tested": hypothesis,
            "ablation_study": {
                "modes_evaluated": list(ablation_results.keys()),
                "results": ablation_results
            },
            "statistical_analysis": statistical_results,
            "conclusion": self._generate_conclusion(ablation_results, statistical_results)
        }
        return report

    def _generate_conclusion(
        self,
        ablation_results: Dict[str, Dict[str, float]],
        statistical_results: Dict[str, Any]
    ) -> str:
        """Generates a natural-language conclusion for the report."""
        if not statistical_results.get("is_significant"):
            return "No statistically significant difference detected between arbitration modes."
        
        hybrid_mttr = ablation_results.get("hybrid", {}).get("avg_mttr_seconds", 0)
        rule_only_mttr = ablation_results.get("rule_only", {}).get("avg_mttr_seconds", 0)
        improvement = statistical_results.get("improvement_percentage", 0)
        
        return (
            f"Hybrid arbitration achieved {improvement:.1f}% MTTR improvement over rule-only baseline "
            f"({hybrid_mttr:.2f}s vs {rule_only_mttr:.2f}s). "
            f"Wilcoxon test confirms statistical significance (p={statistical_results['p_value']:.4f} < 0.05). "
            f"Hypothesis H4 is supported: hybrid arbitration outperforms static rules on medium-severity faults."
        )

    def save_report(self, report: Dict[str, Any]) -> None:
        """Appends the report to the JSON log file."""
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

    def to_markdown_table(self, ablation_results: Dict[str, Dict[str, float]]) -> str:
        """Converts ablation results into a Markdown table for the research paper."""
        md = "| Arbitration Mode | Avg MTTR (s) | Thrashing Events | Episodes |\n"
        md += "|---|---|---|---|\n"
        for mode, metrics in ablation_results.items():
            md += f"| {mode} | {metrics['avg_mttr_seconds']:.2f} | {metrics['total_thrashing_events']} | {metrics['episodes_evaluated']} |\n"
        return md