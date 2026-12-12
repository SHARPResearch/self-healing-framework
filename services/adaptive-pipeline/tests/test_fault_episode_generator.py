"""
test_fault_episode_generator.py
Tests to prove our Chaos Simulator generates valid ablation study data.
"""
from app.fault_episode_generator import FaultEpisodeGenerator

def test_generator_creates_correct_number_of_episodes():
    """The generator should create exactly the requested number of episodes."""
    gen = FaultEpisodeGenerator()
    episodes = gen.generate_episodes(num_episodes=50)
    assert len(episodes) == 50

def test_generator_includes_required_fields():
    """Each episode must contain MTTR and thrashing data for both engines."""
    gen = FaultEpisodeGenerator()
    episodes = gen.generate_episodes(num_episodes=5)
    first_ep = episodes[0]
    
    required_keys = ["episode_id", "service_id", "fault_type", "severity", 
                     "baseline_mttr", "rl_mttr", "baseline_thrashing", "rl_thrashing"]
    for key in required_keys:
        assert key in first_ep, f"Missing key: {key}"

def test_generator_produces_varied_severities():
    """The generator should not produce the same severity for every episode."""
    gen = FaultEpisodeGenerator()
    episodes = gen.generate_episodes(num_episodes=20)
    severities = set(ep["severity"] for ep in episodes)
    assert len(severities) > 1, "Generator should produce varied severities"