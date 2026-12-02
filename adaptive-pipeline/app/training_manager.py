"""
training_manager.py
The "work Manager" for Component 3.
Orchestrates the Replay Buffer, DQN Trainer, and Outcome Evaluation.
"""
import json
import os
import numpy as np
from collections import deque
from .replay_buffer import ReplayBuffer
from .dqn_trainer import DQNTrainer
from .reward_calculator import RewardCalculator
from .dueling_dqn import RecoveryAction

class TrainingManager:
    def __init__(self, state_dim=55, action_dim=11, log_dir="outputs"):
        self.buffer = ReplayBuffer(capacity=1000)
        self.trainer = DQNTrainer(state_dim=state_dim, action_dim=action_dim)
        self.calculator = RewardCalculator()
        self.log_dir = log_dir
        os.makedirs(self.log_dir, exist_ok=True)
        self.loss_log_file = os.path.join(self.log_dir, "training_loss.json")
        
        # Track pending actions to evaluate later
        # Key: service_id, Value: (state, action_enum, score_before, timestamp)
        self.pending_actions = {}
        self.loss_history = []

    def record_action(self, service_id: str, state: np.ndarray, action: RecoveryAction, score_before: float):
        """Step 1: Record the action taken."""
        self.pending_actions[service_id] = (state, action, score_before)

    def evaluate_and_learn(self, current_anomalies: list):
        """Step 2 & 3: Check outcomes, calculate reward, and push to buffer."""
        for anomaly in current_anomalies:
            service_id = anomaly.get('service_id')
            if service_id not in self.pending_actions:
                continue
            
            state, action, score_before = self.pending_actions.pop(service_id)
            score_after = float(anomaly.get('anomaly_score', score_before)) # Fallback to before if missing
            
            # Calculate Reward
            reward = self.calculator.calculate_reward(
                anomaly_score_before=score_before,
                anomaly_score_after=score_after,
                action=action,
                is_conflict=False
            )
            
            # Push to Memory (Next state is current state for simplicity in this loop)
            self.buffer.push(state, action.value, reward, state, done=False)
            
        # Step 4: Learn from Memory
        if len(self.buffer) >= 32: # Minimum batch size
            states, actions, rewards, next_states, dones = self.buffer.sample(batch_size=32)
            loss = self.trainer.update(states, actions, rewards, next_states, dones)
            self.loss_history.append(loss)
            self._save_loss_log()

    def _save_loss_log(self):
        """Save the last 50 loss values for the frontend chart."""
        with open(self.loss_log_file, 'w') as f:
            json.dump(self.loss_history[-50:], f)

    def get_policy_net(self):
        """Return the trained network for inference."""
        return self.trainer.policy_net