"""
statistical_analyzer.py
The "Statistician" for Component 3.
Uses the Wilcoxon Signed-Rank Test to prove that RL improvements are statistically significant,
not just luck (per Research Blueprint §3.4 and Component 3 §13).
"""
import numpy as np
from scipy.stats import wilcoxon
from typing import List, Dict, Any

class StatisticalAnalyzer:
    def compare_mttr(
        self, 
        baseline_mttrs: List[float], 
        adaptive_mttrs: List[float], 
        alpha: float = 0.05
    ) -> Dict[str, Any]:
        """
        Runs the paired Wilcoxon Signed-Rank Test on two lists of MTTRs.
        Returns the p-value and a boolean indicating statistical significance.
        """
        if len(baseline_mttrs) != len(adaptive_mttrs) or len(baseline_mttrs) == 0:
            return {"error": "Lists must be of equal length and non-empty"}

        # Wilcoxon test is perfect for MTTR because MTTR data is rarely normally distributed
        stat, p_value = wilcoxon(baseline_mttrs, adaptive_mttrs)
        
        is_significant = p_value < alpha
        
        return {
            "test_name": "wilcoxon_signed_rank",
            "statistic": float(stat),
            "p_value": float(p_value),
            "alpha": alpha,
            "is_significant": bool(is_significant),
            "median_baseline_mttr": float(np.median(baseline_mttrs)),
            "median_adaptive_mttr": float(np.median(adaptive_mttrs)),
            "improvement_percentage": float(((np.median(baseline_mttrs) - np.median(adaptive_mttrs)) / np.median(baseline_mttrs)) * 100)
        }