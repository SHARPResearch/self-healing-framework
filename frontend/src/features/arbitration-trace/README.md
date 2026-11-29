# Arbitration Trace Viewer (Component 3 Frontend)

This module visualizes the live decisions made by the Hybrid Arbitrator (§8.2).

## Key Features
1. **Live Feed:** Polls the backend every 5 seconds for new arbitration decisions.
2. **Summary Stats:** Shows total decisions, RL vs Rule win counts, and average RL confidence.
3. **Interactive Table:** Filter by winning engine and click any row to see the full JSON reasoning trace.
4. **LLM Integration:** The reasoning trace shown in the modal is the exact data fed to the LLM Copilot (Component 4) for post-mortem generation.