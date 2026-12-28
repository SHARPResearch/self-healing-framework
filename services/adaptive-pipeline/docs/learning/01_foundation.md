# Module 1: Foundation & Data Access

## 1. Configuration Management (`config.py`)
- **Concept:** We use `pydantic-settings` to manage environment variables.
- **Why?** It provides type safety. If `dqn_learning_rate` is supposed to be a float, Pydantic ensures it is a float. It prevents "silent bugs" where a string "0.01" breaks the math later.
- **Key Setting:** `arbitration_mode` determines if the system runs in `hybrid`, `rule_only`, or `rl_preferred` mode. This is the "switch" for our experiments.

## 2. Database Connectivity (`db.py`)
- **Concept:** A centralized connection factory.
- **Mechanism:** It manually parses the `.env` file to ensure the `ANOMALY_DB_URL` is in the OS environment before `psycopg` tries to connect.
- **Resilience:** If the DB is down, `get_conn()` raises a ValueError immediately, preventing the agent from running with stale data.

## 3. The Data Readers (`db_reader.py`)
This module acts as the "Librarian" for the RL Agent. It fetches four critical datasets:
1.  **Shadow Records:** Used for *Offline Policy Evaluation*. We check what the RL agent *would* have done vs what actually happened.
2.  **Decision Log:** Used to align the RL agent with the Rule Engine. We need to know the `blast_factor` and `centrality` to build the GCN state.
3.  **Anomaly Events:** The primary input for the `StateAssembler`. Contains `anomaly_score`, `severity`, and `deviation_sigma`.
4.  **Action History:** Used for the *Reward Function*. If an action was taken recently and the anomaly persisted, the reward is negative.

## Integration Point
- `live_rl_agent.py` calls `db_reader.fetch_anomaly_events()` every 10 seconds.
- The data is passed to `state_assembler.py` to create the 55-dim vector.