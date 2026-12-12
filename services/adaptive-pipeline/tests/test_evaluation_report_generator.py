"""
test_evaluation_report_generator.py
Tests to prove our Research Report Writer correctly formats evaluation data.
"""
import os
import json
from app.evaluation_report_generator import EvaluationReportGenerator


def test_report_generation_includes_all_sections():
    """The report must contain ablation study, statistical analysis, and conclusion."""
    generator = EvaluationReportGenerator(log_dir="test_outputs")
    
    ablation_results = {
        "rule_only": {"avg_mttr_seconds": 60.0, "total_thrashing_events": 10, "episodes_evaluated": 50},
        "hybrid": {"avg_mttr_seconds": 35.0, "total_thrashing_events": 3, "episodes_evaluated": 50}
    }
    statistical_results = {
        "p_value": 0.003,
        "is_significant": True,
        "improvement_percentage": 41.7
    }
    
    report = generator.generate_report(ablation_results, statistical_results, hypothesis="H4")
    
    assert "ablation_study" in report
    assert "statistical_analysis" in report
    assert "conclusion" in report
    assert "41.7%" in report["conclusion"]


def test_markdown_table_generation():
    """The Markdown table must be properly formatted for the research paper."""
    generator = EvaluationReportGenerator(log_dir="test_outputs")
    
    ablation_results = {
        "rule_only": {"avg_mttr_seconds": 60.0, "total_thrashing_events": 10, "episodes_evaluated": 50},
        "hybrid": {"avg_mttr_seconds": 35.0, "total_thrashing_events": 3, "episodes_evaluated": 50}
    }
    
    md_table = generator.to_markdown_table(ablation_results)
    
    assert "| Arbitration Mode |" in md_table
    assert "| rule_only |" in md_table
    assert "| hybrid |" in md_table
    assert "60.00" in md_table
    assert "35.00" in md_table


def test_report_persistence():
    """The report must be saved to disk as valid JSON."""
    generator = EvaluationReportGenerator(log_dir="test_outputs")
    
    report = generator.generate_report({}, {"p_value": 0.5, "is_significant": False}, "H1")
    generator.save_report(report)
    
    assert os.path.exists("test_outputs/evaluation_report.json")
    
    with open("test_outputs/evaluation_report.json") as f:
        data = json.load(f)
    assert len(data) == 1
    
    # Cleanup
    os.remove("test_outputs/evaluation_report.json")
    os.rmdir("test_outputs")