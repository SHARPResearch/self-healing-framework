"""
test_full_evaluation_pipeline.py
Integration test proving the complete evaluation pipeline works end-to-end.
This test runs: Episode Generation → Ablation Study → Statistical Analysis → Report Generation
"""
import os
import json
from app.fault_episode_generator import FaultEpisodeGenerator
from app.ablation_runner import AblationRunner
from app.statistical_analyzer import StatisticalAnalyzer
from app.evaluation_report_generator import EvaluationReportGenerator


def test_full_pipeline_generates_valid_report():
    """The full pipeline must generate a complete evaluation report with all sections."""
    # Step 1: Generate 50 fault episodes
    gen = FaultEpisodeGenerator()
    episodes = gen.generate_episodes(num_episodes=50)
    assert len(episodes) == 50
    
    # Step 2: Run ablation study across all 4 modes
    runner = AblationRunner()
    ablation_results = runner.run_ablation_study(episodes)
    assert len(ablation_results) == 4  # rule_only, rl_preferred, hybrid, rule_preferred
    
    # Step 3: Extract MTTR lists for statistical test
    baseline_mttrs = [ep["baseline_mttr"] for ep in episodes]
    adaptive_mttrs = [ep["rl_mttr"] for ep in episodes]
    
    # Step 4: Run Wilcoxon statistical test
    analyzer = StatisticalAnalyzer()
    statistical_results = analyzer.compare_mttr(baseline_mttrs, adaptive_mttrs)
    assert "p_value" in statistical_results
    
    # Step 5: Generate final report
    report_gen = EvaluationReportGenerator(log_dir="test_outputs")
    report = report_gen.generate_report(ablation_results, statistical_results, hypothesis="H4")
    report_gen.save_report(report)
    
    # Verify report structure
    assert "ablation_study" in report
    assert "statistical_analysis" in report
    assert "conclusion" in report
    
    # Verify file was saved
    assert os.path.exists("test_outputs/evaluation_report.json")
    
    with open("test_outputs/evaluation_report.json") as f:
        saved_data = json.load(f)
    assert len(saved_data) == 1
    
    # Cleanup
    os.remove("test_outputs/evaluation_report.json")
    os.rmdir("test_outputs")


def test_full_pipeline_detects_hybrid_advantage():
    """The pipeline must show hybrid mode outperforming rule_only on medium-severity faults."""
    gen = FaultEpisodeGenerator()
    episodes = gen.generate_episodes(num_episodes=100)
    
    # Force all episodes to MEDIUM severity to isolate RL advantage
    for ep in episodes:
        ep["severity"] = "MEDIUM"
        ep["rl_mttr"] = 25.0  # RL is much faster on ambiguous faults
        ep["baseline_mttr"] = 70.0  # Rule engine struggles
    
    runner = AblationRunner()
    ablation_results = runner.run_ablation_study(episodes)
    
    # Hybrid should use RL on medium severity, so it should be faster
    assert ablation_results["hybrid"]["avg_mttr_seconds"] < ablation_results["rule_only"]["avg_mttr_seconds"]
    
    # Generate report to verify conclusion
    analyzer = StatisticalAnalyzer()
    baseline_mttrs = [ep["baseline_mttr"] for ep in episodes]
    adaptive_mttrs = [ep["rl_mttr"] for ep in episodes]
    stat_results = analyzer.compare_mttr(baseline_mttrs, adaptive_mttrs)
    
    report_gen = EvaluationReportGenerator(log_dir="test_outputs")
    report = report_gen.generate_report(ablation_results, stat_results, "H4")
    
    assert "improvement" in report["conclusion"].lower()
    assert stat_results["is_significant"] is True
    
    # Cleanup
    if os.path.exists("test_outputs/evaluation_report.json"):
        os.remove("test_outputs/evaluation_report.json")
        os.rmdir("test_outputs")