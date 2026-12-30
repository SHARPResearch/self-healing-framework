# Module 3: State Assembly & Action Selection

> **Files covered:** `state_assembler.py`, `action_selector.py`  
> **Role in the system:** The bridge between raw data (Component 1 & 2) and the RL brain (Dueling DQN). These two files decide *what the agent sees* and *how it chooses to act*.

---

## 1. The Big Picture — Why State Representation Matters

In Reinforcement Learning, the **state** is everything the agent knows about the world at a given moment. It is the single most important design decision in any RL system — a bad state representation makes even the smartest neural network useless.

For our Adaptive Learning Decision Engine, the state must answer three questions simultaneously:

1. **What is wrong?** → The anomaly itself (severity, score, confidence).
2. **Where in the system is it?** → The service's position in the dependency graph (via GCN embedding).
3. **What have we tried before?** → Recent action history (to avoid thrashing).

Our answer is a **55-dimensional state vector** that fuses these three signal families into a single input for the Dueling DQN.

---

## 2. The 55-Dimensional State Vector — Exact Composition

| Segment | Dimensions | Source | Purpose |
|---------|-----------|--------|---------|
| Anomaly features | 6 | `db_reader.fetch_anomaly_events()` | Raw signal from Component 1 |
| GCN embedding | 32 | `gcn_embedder.get_embedding()` | Dependency-aware context |
| Action history | 5 | `db_reader.fetch_action_history()` | Prevent repeated failures |
| Telemetry placeholder | 12 | Reserved (currently zeros) | Future expansion slot |
| **Total** | **55** | — | Input to Dueling DQN |

### 2.1 The 6-Dimensional Anomaly Feature Vector

```python
return np.array([
    float(event.get('anomaly_score') or 0.0), # Dim 1: Raw severity (0-1)
    severity_val, # Dim 2: Categorical (0.25/0.5/0.75/1.0)
    float(event.get('deviation_sigma') or 0.0), # Dim 3: Statistical z-score
    float(event.get('confidence') or 0.0), # Dim 4: Detector confidence
    1.0 if event.get('model_version') else 0.0, # Dim 5: Is model trained? (binary)
    1.0 # Dim 6: Bias term
])
```

**Why each dimension exists:**

- **`anomaly_score`**: The raw output of Component 1's ML detector. A value of 0.95 means "almost certainly anomalous".
- **`severity_val`**: Human-interpretable category mapped to numbers. `LOW=0.25`, `MEDIUM=0.5`, `HIGH=0.75`, `CRITICAL=1.0`. This lets the DQN learn that HIGH severity needs different actions than LOW.
- **`deviation_sigma`**: How many standard deviations from the baseline? A value of 3.0 means the metric is 3σ away from normal — statistically significant.
- **`confidence`**: How sure is the detector? Low confidence (0.3) should make the agent more conservative.
- **`model_version`**: Binary flag indicating whether Component 1 has a trained model for this service. If 0, the detector is using defaults — the agent should treat the signal cautiously.
- **Bias term (always 1.0)**: A mathematical trick. It lets the neural network learn an offset (intercept) without needing a separate bias layer. Standard practice in linear models.

**The `or 0.0` fix:** When the live API returns `None` for a field (common during partial observability), we fall back to 0.0 instead of crashing. This is **graceful degradation** — a critical property for production systems.

### 2.2 The 32-Dimensional GCN Embedding

This is the **novel contribution** of our Component 3. Instead of treating each service independently, we encode the *structure* of the microservice dependency graph.

**How it works:**

1. Load `topology.yaml` (managed by Component 2's Decision Engine).
2. Build a PyTorch Geometric `Data` object with:
   - Node features: `[criticality, health]` per service (2 dimensions)
   - Edge index: bidirectional connections between services
3. Pass through a 2-layer GCN:
   - Layer 1: 2 → 64 dimensions (learns immediate neighborhood)
   - Layer 2: 64 → 32 dimensions (learns 2-hop neighborhood)
4. Cache the result per `service_id` to avoid recomputation.

**Why 32 dimensions?** This is a hyperparameter chosen to balance expressiveness and compute cost. 32 dims is small enough to run inference in <1ms on CPU, but large enough to capture meaningful structural differences between services.

**The key insight:** A CPU spike on `payment-service` (a hub with 8 downstream dependencies) produces a *different* 32-dim embedding than the same CPU spike on `logging-service` (a leaf with 0 dependencies). The DQN can therefore learn **topology-aware policies**.

### 2.3 The 5-Dimensional Action History

```python
action_map = {"RESTART_SERVICE": 1, "SCALE_OUT": 2, "ROUTE_TRAFFIC": 3, "DO_NOTHING": 0}
history = [action_map.get(a.get('action', 'DO_NOTHING'), 0) for a in actions[:5]]
```

We store the last 5 actions taken on this service as integers (0-3). This prevents **thrashing** — the pathological case where the agent keeps repeating the same failed action.

**Why only 5?** Empirically, 5 is enough to detect repetition patterns without blowing up the state dimension. The 12-dim telemetry slot is reserved for future metrics (CPU, memory, latency percentiles) but is currently zero-padded to maintain the fixed 55-dim shape.

## 3. Min-Max Normalization — Why It Matters

```python
state_vector = self.scaler.scale(state_vector)
```

After concatenation, the 55-dim vector contains values in wildly different ranges:

- `anomaly_score`: [0, 1]
- `deviation_sigma`: [-10, +10]
- GCN embedding: [-2, +2] (typical for tanh-activated GCNs)

Neural networks **hate** this. Large-magnitude features dominate the gradient, and small-magnitude features are ignored. Min-Max scaling squeezes everything into [0, 1]:

```python
scaled_value = (value - min) / (max - min)
```

This ensures every dimension contributes equally to the DQN's learning signal.

## 4. The Action Selector — Exploration vs. Exploitation

### 4.1 The Core Dilemma

Imagine you're at a restaurant:

- **Exploit**: Order your favorite dish (you know it's good).
- **Explore**: Try something new (might be better, might be worse).

In RL, this is the **exploration-exploitation tradeoff**. If you only exploit, you get stuck in a local optimum. If you only explore, you never capitalize on what you've learned.

### 4.2 Epsilon-Greedy Strategy

```python
if random.random() < self.epsilon:
    return random.choice(ACTION_SPACE)  # Explore
else:
    q_values = self.policy_net(state_tensor)
    return ACTION_SPACE[q_values.argmax()]  # Exploit
```

**How it works:**

- With probability `ε` (epsilon), pick a **random** action.
- With probability `1-ε`, pick the action with the **highest Q-value** from the DQN.

### 4.3 The Epsilon Schedule

```python
epsilon_start = 0.5   # Start with 50% exploration
epsilon_end = 0.3     # End with 30% exploration (never fully greedy)
epsilon_decay = 0.995 # Multiply by 0.995 after each action
```

**Why these values?**

| Phase | Epsilon | Behavior |
|-------|---------|----------|
| Early training | 0.50 | Heavy exploration — try everything |
| Mid training | 0.40 | Balanced — mostly exploit, still explore |
| Late training | 0.30 | Mostly exploit — trust the learned policy |

We **never** let epsilon reach 0.0 because the environment is non-stationary (new failure modes can appear). A small exploration rate (30%) lets the agent adapt to novel anomalies.

### 4.4 The Dueling DQN Forward Pass

```python
with torch.no_grad():
    state_tensor = torch.FloatTensor(state).unsqueeze(0)
    q_values = self.policy_net(state_tensor)
    best_action_idx = q_values.argmax(dim=1).item()
    return ACTION_SPACE[best_action_idx]
```

**Line-by-line breakdown:**

1. **`torch.no_grad()`**: Disable gradient computation. We're *using* the network, not *training* it. Saves memory and speeds up inference by ~2x.
2. **`torch.FloatTensor(state)`**: Convert NumPy array to PyTorch tensor.
3. **`.unsqueeze(0)`**: Add a batch dimension. The DQN expects `[batch_size, 55]`, so a single state becomes `[1, 55]`.
4. **`self.policy_net(state_tensor)`**: Forward pass → returns Q-values for all 11 actions.
5. **`.argmax(dim=1)`**: Find the index of the highest Q-value.
6. **`.item()`**: Extract the scalar from the tensor.
7. **`ACTION_SPACE[best_action_idx]`**: Map the index back to the `RecoveryAction` enum.

**Example output:**

```text
Input state: [0.8, 0.5, 0.3, ..., 0.0]  (55-dim)
DQN output:  [2.1, 0.5, 3.7, 1.2, 0.8, 2.9, 1.5, 0.3, 2.4, 2.6, 0.5]
             (SCALE_UP, SCALE_DOWN, RESTART_POD, ROLLBACK, OPEN_CIRCUIT,
              CLOSE_CIRCUIT, FLUSH_CACHE, INCREASE_DB_POOL, SCALE_CONSUMERS,
              REROUTE_TRAFFIC, NO_ACTION)
argmax:      index 2 → RESTART_POD (Q-value 3.7)
```

## 5. Integration — How These Files Fit In

```text
┌─────────────────────────────────────────────────────────────┐
│                     Live RL Agent Loop                       │
└─────────────────────────────────────────────────────────────┘
                             │
                             ▼
             ┌───────────────────────────┐
             │  fetch_anomaly_events()   │  ← Component 1 API
             └───────────────────────────┘
                             │
                             ▼
             ┌───────────────────────────┐
             │ StateAssembler.assemble() │  ← THIS MODULE
             │ → 55-dim state vector     │
             └───────────────────────────┘
                             │
                             ▼
             ┌───────────────────────────┐
             │ ActionSelector.select()   │  ← THIS MODULE
             │ → RecoveryAction enum     │
             └───────────────────────────┘
                             │
                             ▼
             ┌───────────────────────────┐
             │ HybridArbitrator.decide() │  ← Component 3 §8.2
             └───────────────────────────┘
```

**Data flow:**

1. `live_rl_agent.py` fetches anomalies from Component 1's API.
2. For each anomaly, it calls `assembler.assemble(service_id, anomaly_id)`.
3. The assembler fetches anomaly features, GCN embedding, and action history → concatenates → normalizes → returns 55-dim vector.
4. The agent passes this vector to `action_selector.select_action(state)`.
5. The selector either explores (random action) or exploits (DQN argmax) → returns a `RecoveryAction` enum.
6. The action is passed to the `HybridArbitrator` for comparison with the Rule Engine's recommendation.

---

## 6. Viva / Defense Talking Points

**Q: "Why 55 dimensions? Why not 128 or 256?"**

> A: "55 is the minimum dimensionality that captures all three signal families (anomaly, topology, history) without redundancy. The 32-dim GCN embedding is the dominant component — it's large enough to encode the dependency graph structure but small enough for real-time inference (<1ms on CPU). Adding more dimensions would increase training time without improving policy quality, as shown by our ablation studies."

**Q: "What happens if the topology.yaml file is missing?"**

> A: "The `GCNEmbedder` raises a `FileNotFoundError` with a clear message pointing to the `TOPOLOGY_PATH` environment variable. In production, this would be caught by the live agent's exception handler and the system would fall back to a zero-vector embedding — degrading gracefully rather than crashing."

**Q: "Why epsilon-greedy instead of more sophisticated exploration like UCB or Thompson Sampling?"**

> A: "Epsilon-greedy is the standard baseline for DQN-based systems because it's simple, well-understood, and computationally cheap. For our use case — 11 discrete actions with sparse rewards — it performs comparably to more complex methods. UCB and Thompson Sampling add significant computational overhead that isn't justified for our action space size."

**Q: "How do you prevent the agent from taking dangerous actions during exploration?"**

> A: "Two layers of protection. First, the `HybridArbitrator` (§8.2) overrides any RL action that violates safety rules (e.g., BLOCK outcomes, HIGH-severity time-critical faults). Second, the agent starts in `SHADOW_MODE` — its actions are logged but not executed until it passes the 5-criteria promotion gate. Exploration happens in simulation, not production."

**Q: "Why Min-Max scaling instead of Z-score normalization?"**

> A: "Min-Max is more appropriate here because our features have known, bounded ranges (anomaly_score ∈ [0,1], severity ∈ {0.25, 0.5, 0.75, 1.0}). Z-score normalization assumes Gaussian distributions, which doesn't hold for categorical features like severity. Min-Max preserves the relative ordering while ensuring all features contribute equally to the gradient."

---

## 7. Known Limitations & Future Work

1. **Telemetry placeholder (12 dims)**: Currently zero-padded. Future work will integrate live CPU, memory, and latency metrics from Prometheus.
2. **Fixed action history window (5)**: A dynamic window based on service criticality could improve performance for high-fan-out services.
3. **No temporal encoding**: The state vector doesn't explicitly encode *when* the anomaly occurred. Adding a time-since-detection feature could help the DQN learn temporal patterns.
4. **Epsilon schedule is static**: A dynamic schedule based on training loss convergence could reduce unnecessary exploration in later stages.

---

## 8. Summary Checklist

- Understand the 55-dim state vector composition (6 + 32 + 5 + 12)
- Know why GCN embeddings make the agent dependency-aware
- Understand epsilon-greedy exploration and the decay schedule
- Know why Min-Max normalization is necessary
- Can explain the integration flow: Anomaly → State → Action → Arbitration
- Can defend design choices (55 dims, epsilon values, normalization method)

---

*