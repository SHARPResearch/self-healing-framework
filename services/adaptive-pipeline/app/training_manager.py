"""
training_manager.py
The "Homework Manager" for Component 3.
Orchestrates ReplayBuffer + DQNTrainer + RewardCalculator with a
ONE-CYCLE-DELAYED outcome evaluation so rewards reflect real recovery.
"""
import json
import os
import time
import logging
import numpy as np
from .replay_buffer import ReplayBuffer
from .dqn_trainer import DQNTrainer
from .reward_calculator import RewardCalculator
from .dueling_dqn import RecoveryAction, ACTION_SPACE

log = logging.getLogger(__name__)

MIN_BUFFER_FOR_TRAIN = 32   # batch size
EVAL_DELAY_SEC = 5          # only grade actions recorded a previous cycle
PENDING_TTL_SEC = 60        # drop stale pending actions


def _action_index(action) -> int:
    """Convert a RecoveryAction (enum or str) to its integer index in ACTION_SPACE."""
    if isinstance(action, str):
        try:
            action = RecoveryAction[action.upper()]
        except (KeyError, ValueError):
            return ACTION_SPACE.index(RecoveryAction.NO_ACTION)
    try:
        return ACTION_SPACE.index(action)
    except ValueError:
        return ACTION_SPACE.index(RecoveryAction.NO_ACTION)


class TrainingManager:
    def __init__(self, state_dim=55, action_dim=11, log_dir="outputs"):
        self.buffer = ReplayBuffer(capacity=1000)
        self.trainer = DQNTrainer(state_dim=state_dim, action_dim=action_dim)
        self.calculator = RewardCalculator()
        self.log_dir = log_dir
        os.makedirs(self.log_dir, exist_ok=True)
        self.loss_log_file = os.path.join(self.log_dir, "training_loss.json")

        # service_id -> (state, action_idx, score_before, recorded_time)
        self.pending_actions = {}
        self.loss_history = []
        self.train_count = 0

    # ── Step 1: record what the agent did THIS cycle ──────────────
    def record_action(self, service_id, state, action, score_before):
        self.pending_actions[service_id] = (
            state, _action_index(action), float(score_before), time.time()
        )

    # ── Steps 2-5: grade LAST cycle's actions, buffer, train ──────
    def evaluate_and_learn(self, current_anomalies):
        now = time.time()
        
        # Build a lookup of current anomaly scores by service_id
        current_scores = {}
        for anomaly in current_anomalies:
            sid = anomaly.get("service_id")
            score = float(anomaly.get("anomaly_score", 0.5))
            current_scores[sid] = score
        
        # Grade ALL pending actions that are old enough
        to_remove = []
        pushed = 0
        
        for service_id, entry in self.pending_actions.items():
            state, action_idx, score_before, recorded = entry
            
            # Skip if not old enough yet
            if now - recorded < EVAL_DELAY_SEC:
                continue
            
            # This action is ready to grade
            to_remove.append(service_id)
            
            # Get the "after" score - use current anomaly if available, else assume no change
            score_after = current_scores.get(service_id, score_before)
            
            action_enum = ACTION_SPACE[action_idx]
            reward = self.calculator.calculate_reward(
                anomaly_score_before=score_before,
                anomaly_score_after=score_after,
                action=action_enum,
                is_conflict=False,
            )
            
            # Push to buffer (next_state = current state for simplicity)
            self.buffer.push(state, action_idx, reward, state, done=False)
            pushed += 1
        
        # Remove graded actions from pending
        for sid in to_remove:
            self.pending_actions.pop(sid, None)
        
        # Drop stale entries
        stale = [s for s, (_, _, _, t) in self.pending_actions.items()
                 if now - t > PENDING_TTL_SEC]
        for s in stale:
            self.pending_actions.pop(s, None)
        
        if pushed:
            log.info(f"📚 Buffer: {len(self.buffer)} transitions (+{pushed} graded this cycle)")
        
        # ── Train only when we have a real batch ──
        if len(self.buffer) < MIN_BUFFER_FOR_TRAIN:
            return None
        
        try:
            states, actions, rewards, next_states, dones = self.buffer.sample(
                batch_size=MIN_BUFFER_FOR_TRAIN)
            loss = self.trainer.update(states, actions, rewards, next_states, dones)
            self.loss_history.append(float(loss))
            self.train_count += 1
            self._save_loss_log()
            log.info(f"🎓 Trained batch #{self.train_count} | loss={loss:.5f} "
                     f"| buffer={len(self.buffer)}")
            return loss
        except Exception as e:
            log.error(f"❌ Training error: {e!r}")
            return None

    def _save_loss_log(self):
        with open(self.loss_log_file, "w") as f:
            json.dump(self.loss_history[-200:], f)

    def get_policy_net(self):
        return self.trainer.policy_net