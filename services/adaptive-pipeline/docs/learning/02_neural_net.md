# Module 2: The Neural Network Brain

## 1. Dueling DQN (`dueling_dqn.py`)
- **Concept:** We use a Dueling Deep Q-Network instead of a standard DQN.
- **Why?** In self-healing, `NO_ACTION` is frequently the correct choice. Dueling architecture separates the *state value* $V(s)$ from the *action advantage* $A(s,a)$. This prevents the network from being biased toward inaction when it is simply uncertain.
- **Architecture:**
  - **Input:** 55-dimensional state vector.
  - **Shared Backbone:** Linear(55 -> 128) -> ReLU -> Linear(128 -> 64) -> ReLU.
  - **Value Head:** Linear(64 -> 32) -> ReLU -> Linear(32 -> 1). Outputs a single scalar.
  - **Advantage Head:** Linear(64 -> 32) -> ReLU -> Linear(32 -> 11). Outputs 11 values (one per action).
- **Aggregation:** $Q(s,a) = V(s) + [A(s,a) - \text{mean}(A(s, \cdot))]$.

## 2. GCN Embedder (`gcn_embedder.py`)
- **Concept:** A Graph Convolutional Network (GCN) that ingests the service dependency graph.
- **Why?** To make the RL agent "dependency-aware". A failure on a hub service (high centrality) requires a different state representation than a failure on a leaf service.
- **Input Data:** `topology.yaml` (managed by Component 2).
- **Node Features:** 2 dimensions per node: `[criticality, health_status]`.
- **Architecture:** Two layers of `GCNConv` (PyTorch Geometric). Layer 1 maps to 64 dims, Layer 2 maps to 32 dims.
- **Output:** A 32-dimensional tensor representing the "structural health" of a specific service.
- **Optimization:** Includes an `embedding_cache` to avoid re-running the GCN on every single poll cycle, saving significant compute time.

## Integration Point
- `GCNEmbedder` is called by `StateAssembler`. It takes the `service_id` of the anomaly and returns a 32-dim tensor.
- This 32-dim tensor is concatenated with telemetry and anomaly data to form the final **55-dim state vector**.
- The 55-dim vector is then fed into `DuelingDQN` to produce the Q-values for the 11 `RecoveryAction`s.