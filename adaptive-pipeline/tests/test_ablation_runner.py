"""
test_ablation_runner.py
Tests to prove our Sports Coach correctly runs episodes through all 4 modes.
"""
from app.ablation_runner import AblationRunner
from app.fault_episode_generator import FaultEpisodeGenerator

def test_runner_evaluates_all_four_modes():
    """The runner must return metrics for rule_only, rl_preferred, hybrid, and rule_preferred."""
    gen = FaultEpisodeGenerator()
    episodes = gen.generate_episodes(num_episodes=10)
    
    runner = AblationRunner()
    results = runner.run_ablation_study(episodes)
    
    assert "rule_only" in results
    assert "rl_preferred" in results
    assert "hybrid" in results
    assert "rule_preferred" in results

def test_rule_only_mode_matches_baseline_exactly():
    """In rule_only mode, the MTTR must exactly match the baseline Rule Engine MTTR."""
    gen = FaultEpisodeGenerator()
    episodes = gen.generate_episodes(num_episodes=5)
    
    runner = AblationRunner()
    results = runner.run_ablation_study(episodes)
    
    # Calculate manual baseline average
    manual_avg = sum(ep["baseline_mttr"] for ep in episodes) / len(episodes)
    
    assert results["rule_only"]["avg_mttr_seconds"] == round(manual_avg, 2)
    assert results["rule_only"]["total_thrashing_events"] == sum(ep["baseline_thrashing"] for ep in episodes)

def test_hybrid_mode_reduces_mttr_on_medium_severity():
    """Hybrid mode should show lower MTTR than rule_only if RL is faster on medium faults."""
    gen = FaultEpisodeGenerator()
    # Force all episodes to be MEDIUM severity to isolate the RL advantage
    episodes = gen.generate_episodes(num_episodes=20)
    for ep in episodes:
        ep["severity"] = "MEDIUM"
        ep["rl_mttr"] = 20.0 # RL is much faster
        ep["baseline_mttr"] = 80.0 # Rule is slow
        
    runner = AblationRunner()
    results = runner.run_ablation_study(episodes)
    
    assert results["hybrid"]["avg_mttr_seconds"] < results["rule_only"]["avg_mttr_seconds"]