"""
run_evaluation.py
Executes the full evaluation harness and writes outputs/evaluation_report.json.
Produces the REAL numbers for Ablation Study C / Hypothesis H4.
"""
import json, os
from app.fault_episode_generator import FaultEpisodeGenerator
from app.ablation_runner import AblationRunner
from app.statistical_analyzer import StatisticalAnalyzer
from app.evaluation_report_generator import EvaluationReportGenerator

def main():
    episodes = FaultEpisodeGenerator().generate_episodes(50)
    ablation = AblationRunner().run_ablation_study(episodes)
    stats = StatisticalAnalyzer().compare_mttr(
        [e["baseline_mttr"] for e in episodes],
        [e["rl_mttr"] for e in episodes])
    report = EvaluationReportGenerator().generate_report(ablation, stats, "H4")
    EvaluationReportGenerator().save_report(report)
    print(json.dumps(report, indent=2))

if __name__ == "__main__":
    main()