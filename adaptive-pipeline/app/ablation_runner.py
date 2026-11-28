"""
ablation_runner.py
The "Sports Coach" for Component 3.
Runs 50 fault episodes through all 4 arbitration modes (§8.3) to generate 
comparative MTTR and thrashing metrics for Ablation Study C (Hypothesis H4).
"""
from typing import List, Dict, Any
from .hybrid_arbitration import ArbitrationMode, SeverityLevel

class AblationRunner:
    def run_ablation_study(self, episodes: List[Dict[str, Any]]) -> Dict[str, Dict[str, float]]:
        """
        Simulates all 4 arbitration modes over the provided episodes.
        Returns aggregated metrics (Avg MTTR, Total Thrashing) per mode.
        """
        modes = [
            ArbitrationMode.RULE_ONLY,
            ArbitrationMode.RL_PREFERRED,
            ArbitrationMode.HYBRID,
            ArbitrationMode.RULE_PREFERRED
        ]
        
        results = {}
        for mode in modes:
            total_mttr = 0.0
            total_thrashing = 0
            
            for ep in episodes:
                severity = ep["severity"]
                
                # Simulate decision routing based on the active mode
                if mode == ArbitrationMode.RULE_ONLY:
                    mttr = ep["baseline_mttr"]
                    thrashing = ep["baseline_thrashing"]
                    
                elif mode == ArbitrationMode.RL_PREFERRED:
                    # RL wins unless catastrophic (simplified for ablation)
                    mttr = ep["rl_mttr"]
                    thrashing = ep["rl_thrashing"]
                    
                elif mode == ArbitrationMode.HYBRID:
                    # High/Critical -> Rule wins. Medium/Low -> RL wins.
                    if severity in ["HIGH", "CRITICAL"]:
                        mttr = ep["baseline_mttr"]
                        thrashing = ep["baseline_thrashing"]
                    else:
                        mttr = ep["rl_mttr"]
                        thrashing = ep["rl_thrashing"]
                        
                elif mode == ArbitrationMode.RULE_PREFERRED:
                    # Mostly Rule, but RL helps if Rule is uncertain (simulated as 20% RL usage on Medium)
                    if severity == "MEDIUM" and ep["baseline_mttr"] > 60.0:
                        mttr = ep["rl_mttr"]
                        thrashing = ep["rl_thrashing"]
                    else:
                        mttr = ep["baseline_mttr"]
                        thrashing = ep["baseline_thrashing"]

                total_mttr += mttr
                total_thrashing += thrashing

            # Calculate averages
            avg_mttr = total_mttr / len(episodes) if episodes else 0.0
            results[mode.value] = {
                "avg_mttr_seconds": round(avg_mttr, 2),
                "total_thrashing_events": total_thrashing,
                "episodes_evaluated": len(episodes)
            }
            
        return results