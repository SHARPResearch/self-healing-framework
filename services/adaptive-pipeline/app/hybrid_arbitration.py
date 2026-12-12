"""
hybrid_arbitration.py
The "Traffic Cop" for Component 3.
Implements the Hybrid Arbitration logic defined in Component 3 §8.2
and the configurable arbitration modes defined in Component 3 §8.3.
"""
from enum import Enum
from typing import Optional


class PolicyOutcome(str, Enum):
    AUTO_EXECUTE = "AUTO_EXECUTE"
    SHADOW_MODE = "SHADOW_MODE"
    BLOCK = "BLOCK"
    HUMAN_LOOP = "HUMAN_LOOP"


class SeverityLevel(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class ArbitrationMode(str, Enum):
    """The 4 configurable modes from Component 3 §8.3."""
    RULE_ONLY = "rule_only"          # RL runs but never used (shadow-only)
    RL_PREFERRED = "rl_preferred"    # RL wins unless rule blocks
    HYBRID = "hybrid"                # Per-scenario arbitration (default)
    RULE_PREFERRED = "rule_preferred"  # Rule wins unless rule confidence < 0.50


class HybridArbitrator:
    def __init__(self, mode: ArbitrationMode = ArbitrationMode.HYBRID):
        self.mode = mode

    # ─────────────────────────────────────────────────────────────
    # PUBLIC ENTRY POINT — dispatches to the active mode
    # ─────────────────────────────────────────────────────────────
    def decide(
        self,
        rule_action: str,
        rule_confidence: float,
        rule_outcome: PolicyOutcome,
        rl_action: str,
        rl_confidence: float,
        severity: SeverityLevel,
    ) -> dict:
        """
        Top-level arbitration. Routes to the active mode's logic.
        Returns a structured decision dictionary with reasoning trace.
        """
        if self.mode == ArbitrationMode.RULE_ONLY:
            return self._rule_only(rule_action, rule_outcome)
        if self.mode == ArbitrationMode.RL_PREFERRED:
            return self._rl_preferred(
                rule_action, rule_outcome, rl_action, rl_confidence
            )
        if self.mode == ArbitrationMode.RULE_PREFERRED:
            return self._rule_preferred(
                rule_action, rule_confidence, rl_action, rl_confidence
            )
        # Default: HYBRID
        return self._hybrid(
            rule_action, rule_confidence, rule_outcome,
            rl_action, rl_confidence, severity,
        )

    # ─────────────────────────────────────────────────────────────
    # MODE 1 — rule_only (§8.3): RL never wins. Used as ablation baseline.
    # ─────────────────────────────────────────────────────────────
    def _rule_only(self, rule_action: str, rule_outcome: PolicyOutcome) -> dict:
        return {
            "winning_action": rule_action,
            "winning_engine": "RULE_ENGINE",
            "mode": ArbitrationMode.RULE_ONLY.value,
            "reason": f"rule_only mode: RL engine is shadow-only, rule outcome={rule_outcome.value}",
        }

    # ─────────────────────────────────────────────────────────────
    # MODE 2 — rl_preferred (§8.3): RL wins unless rule BLOCKs/HUMANs.
    # ─────────────────────────────────────────────────────────────
    def _rl_preferred(
        self, rule_action: str, rule_outcome: PolicyOutcome,
        rl_action: str, rl_confidence: float
    ) -> dict:
        if rule_outcome in (PolicyOutcome.HUMAN_LOOP, PolicyOutcome.BLOCK):
            return {
                "winning_action": rule_action,
                "winning_engine": "RULE_ENGINE",
                "mode": ArbitrationMode.RL_PREFERRED.value,
                "reason": f"rl_preferred: safety veto — rule outcome={rule_outcome.value}",
            }
        return {
            "winning_action": rl_action,
            "winning_engine": "RL_ENGINE",
            "mode": ArbitrationMode.RL_PREFERRED.value,
            "reason": f"rl_preferred: RL wins with confidence {rl_confidence:.3f}",
        }

    # ─────────────────────────────────────────────────────────────
    # MODE 3 — rule_preferred (§8.3): Rule wins unless rule confidence < 0.50.
    # ─────────────────────────────────────────────────────────────
    def _rule_preferred(
        self, rule_action: str, rule_confidence: float,
        rl_action: str, rl_confidence: float
    ) -> dict:
        if rule_confidence < 0.50 and rl_confidence >= 0.50:
            return {
                "winning_action": rl_action,
                "winning_engine": "RL_ENGINE",
                "mode": ArbitrationMode.RULE_PREFERRED.value,
                "reason": f"rule_preferred: rule uncertain ({rule_confidence:.3f} < 0.50), RL takes over",
            }
        return {
            "winning_action": rule_action,
            "winning_engine": "RULE_ENGINE",
            "mode": ArbitrationMode.RULE_PREFERRED.value,
            "reason": f"rule_preferred: rule confident ({rule_confidence:.3f} >= 0.50)",
        }

    # ─────────────────────────────────────────────────────────────
    # MODE 4 — hybrid (§8.2): The full Decision Policy Matrix.
    # ─────────────────────────────────────────────────────────────
    def _hybrid(
        self,
        rule_action: str,
        rule_confidence: float,
        rule_outcome: PolicyOutcome,
        rl_action: str,
        rl_confidence: float,
        severity: SeverityLevel,
    ) -> dict:
        # 1. Safety veto: RL cannot override a safety block or human loop
        if rule_outcome in (PolicyOutcome.HUMAN_LOOP, PolicyOutcome.BLOCK):
            return {
                "winning_action": rule_action,
                "winning_engine": "RULE_ENGINE",
                "mode": ArbitrationMode.HYBRID.value,
                "reason": f"Safety veto: Rule engine outcome is {rule_outcome.value}",
            }
        # 2. Time-critical: High severity always goes to the deterministic Rule Engine
        if severity in (SeverityLevel.CRITICAL, SeverityLevel.HIGH):
            return {
                "winning_action": rule_action,
                "winning_engine": "RULE_ENGINE",
                "mode": ArbitrationMode.HYBRID.value,
                "reason": f"Time-critical: Severity is {severity.value}",
            }
        # 3. RL Uncertainty: If RL is unsure, fall back to rules
        if rl_confidence < 0.60:
            return {
                "winning_action": rule_action,
                "winning_engine": "RULE_ENGINE",
                "mode": ArbitrationMode.HYBRID.value,
                "reason": f"RL uncertain: Confidence {rl_confidence:.3f} < 0.60",
            }
        # 4. Rule Uncertainty: If Rule is unsure but RL is confident, let RL drive
        if rule_confidence < 0.60 and rl_confidence >= 0.60:
            return {
                "winning_action": rl_action,
                "winning_engine": "RL_ENGINE",
                "mode": ArbitrationMode.HYBRID.value,
                "reason": f"Rule uncertain: Rule conf {rule_confidence:.3f} < 0.60, RL conf {rl_confidence:.3f} >= 0.60",
            }
        # 5. Adaptive Signal: Medium severity is where RL shines
        if severity == SeverityLevel.MEDIUM:
            return {
                "winning_action": rl_action,
                "winning_engine": "RL_ENGINE",
                "mode": ArbitrationMode.HYBRID.value,
                "reason": "Adaptive signal: Severity is MEDIUM and RL is confident",
            }
        # 6. Default Fallback
        return {
            "winning_action": rule_action,
            "winning_engine": "RULE_ENGINE",
            "mode": ArbitrationMode.HYBRID.value,
            "reason": "Default fallback to Rule Engine",
        }