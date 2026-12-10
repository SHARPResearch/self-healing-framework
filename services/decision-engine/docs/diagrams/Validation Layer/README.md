# Validation Layer

The Validation Layer is the trust-and-safety gate between action selection and execution. It combines confidence, risk, dependency conflicts, and repeated failures into one policy outcome: `AUTO_EXECUTE`, `SHADOW_MODE`, `BLOCK`, or `HUMAN_LOOP`.

## Validation Architecture

```mermaid
flowchart TD
    RA["RecoveryAction<br/>action, service, confidence<br/>base risk, blast analysis, guardrails"]

    CF["compute_confidence()<br/>blended confidence x graph certainty"]
    CB["Confidence bands<br/>HIGH >= 0.85<br/>MEDIUM >= 0.60<br/>LOW < 0.60"]

    RF["count recent failures<br/>same service and action<br/>last 30 minutes"]
    RC["classify_risk()<br/>max of base risk<br/>blast recommended risk<br/>repeat-failure bump"]
    RL["RiskLevel<br/>LOW / MEDIUM / HIGH"]

    CD["detect_conflicts()<br/>1. in-flight same service<br/>2. in-flight upstream or downstream neighbor<br/>3. repeat failure >= 2"]
    CR["ConflictReport<br/>has_conflict, kind, details"]

    PM{"decide_outcome()<br/>Decision Policy Matrix"}
    AUTO["AUTO_EXECUTE"]
    SHADOW["SHADOW_MODE"]
    BLOCK["BLOCK"]
    HUMAN["HUMAN_LOOP"]

    SP["build_shadow_payload()<br/>counterfactual record"]
    EP["escalation_payload<br/>human review context"]
    VR["ValidationResult<br/>outcome, reason, confidence<br/>risk, conflict, payloads"]

    RA --> CF
    CF --> CB
    RA --> RF
    RF --> RC
    RA --> CD
    CB --> PM
    RC --> RL
    RL --> PM
    CD --> CR
    CR --> PM

    PM -->|"conflict detected"| BLOCK
    PM -->|"risk HIGH"| HUMAN
    PM -->|"confidence LOW"| BLOCK
    PM -->|"confidence HIGH + risk LOW"| AUTO
    PM -->|"otherwise"| SHADOW

    SHADOW --> SP
    HUMAN --> EP
    AUTO --> VR
    BLOCK --> VR
    SHADOW --> VR
    HUMAN --> VR
```

## Policy Matrix

```mermaid
flowchart LR
    START["Evaluate a candidate decision"]
    C1{"Dependency conflict?"}
    C2{"Risk HIGH?"}
    C3{"Confidence LOW?"}
    C4{"Confidence HIGH<br/>and risk LOW?"}
    A["AUTO_EXECUTE"]
    S["SHADOW_MODE"]
    B["BLOCK"]
    H["HUMAN_LOOP"]

    START --> C1
    C1 -->|yes| B
    C1 -->|no| C2
    C2 -->|yes| H
    C2 -->|no| C3
    C3 -->|yes| B
    C3 -->|no| C4
    C4 -->|yes| A
    C4 -->|no| S
```

## Validation Sequence

```mermaid
sequenceDiagram
    participant JOB as poll_and_decide
    participant VAL as validate
    participant CONF as confidence
    participant RISK as risk classifier
    participant CON as conflict detector
    participant POL as policy matrix
    participant SH as shadow builder
    participant ESC as escalation queue

    JOB->>VAL: validate(recovery_action, ctx)
    VAL->>CONF: compute_confidence(blended, detection, rule_base, ctx)
    CONF-->>VAL: ConfidenceBreakdown
    VAL->>RISK: classify_risk(base_risk, blast, repeat_failure_count)
    RISK-->>VAL: RiskLevel and rationale
    VAL->>CON: detect_conflicts(service_id, action, ctx)
    CON-->>VAL: ConflictReport
    VAL->>POL: decide_outcome(confidence, risk, conflict)
    POL-->>VAL: outcome and reason
    alt SHADOW_MODE
        VAL->>SH: build_shadow_payload()
        SH-->>VAL: shadow record
    else HUMAN_LOOP
        VAL-->>ESC: escalation payload
    end
    VAL-->>JOB: ValidationResult
```

## Confidence Calculation

```text
blended   = 0.6 × detection_confidence + 0.4 × rule_base_confidence
certainty = graph certainty multiplier
effective = blended × certainty
```

Graph certainty penalties:

| Condition | Multiplier |
|---|---|
| Missing service id | `0.3` |
| Service not in graph | `0.5` |
| No upstream and no downstream neighbors | `0.7` |
| More than 10 neighbor anomalies | `0.9` |

## Code Map

| Responsibility | Implementation |
|---|---|
| Validation orchestration | `app/decision/validation/validator.py::validate()` |
| Confidence and graph certainty | `app/decision/validation/confidence.py` |
| Risk classification | `app/decision/validation/risk_classifier.py::classify_risk()` |
| Conflict detection | `app/decision/validation/conflict_detector.py::detect_conflicts()` |
| Policy matrix | `app/decision/validation/policy_matrix.py::decide_outcome()` |
| Shadow payload | `app/decision/validation/shadow.py::build_shadow_payload()` |
| Validation result models | `app/decision/validation/result.py` |
| Persistent repeat-failure count | `app/persistence/postgres.py::count_recent_failures()` |
| In-flight action checks | `app/persistence/postgres.py::list_in_flight()`, `list_in_flight_multi()` |

## Implementation Notes

- Conflict detection is the strongest veto and is evaluated first.
- `risk == HIGH` maps to `HUMAN_LOOP`.
- Low confidence maps to `BLOCK`.
- High confidence plus low risk maps to `AUTO_EXECUTE`.
- Everything else, including high confidence with medium risk, maps to `SHADOW_MODE`.
- Conflict and repeat-failure lookups fail open: a temporary database error is treated as no conflict rather than blocking the full pipeline.
- The validator does not persist results. The caller writes decisions, shadow records, and escalations.
