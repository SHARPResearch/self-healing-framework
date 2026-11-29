# RL Policy Dashboard (Component 3 Frontend)

This module provides the real-time visualization layer for the **Adaptive Learning Decision Engine** (Component 3).

## Architecture
- **Data Layer:** `data/useRlPolicy.ts` uses the `usePoll` hook to fetch metrics from the backend every 10 seconds.
- **Components:** Built using pure Tailwind CSS and `lucide-react` icons to avoid heavy charting dependencies (e.g., Recharts) and keep the bundle size small.
- **Integration:** Registered in `App.tsx` and linked from the `DecisionEnginePage`.

## Key Visualizations
1. **Policy Status Badge:** Shows if the agent is in `LIVE`, `SHADOW_MODE`, or `DEGRADED`.
2. **Win Rate Card:** Tracks offline (60%) and shadow (55%) win rates against the §7.3 promotion thresholds.
3. **Q-Value Chart:** Visualizes the Dueling DQN's output for all 11 discrete recovery actions.
4. **Learning Progress:** SVG line chart showing training loss convergence over time.