# Safety Guardrails

The Safety Guardrails stage protects real recovery actions and routes high-risk decisions to a human. It has two paths: automated guardrails for `AUTO_EXECUTE`, and a three-attempt Gmail escalation flow for `HUMAN_LOOP`.

## Guardrail Check Flow

```mermaid
flowchart TD
    A["Decision with policy AUTO_EXECUTE"]
    B["guardrails.check()"]
    C["1. cooldown.check()<br/>per service window<br/>default 300s"]
    D["2. action_counter.check()<br/>sliding one-hour count<br/>default cap 3"]
    E["3. idempotency.check()<br/>same service + action + anomaly<br/>default TTL 24h"]
    F{"Any blocker?"}
    BLOCK["GuardrailVerdict<br/>allowed = false<br/>policy becomes BLOCK"]
    ALLOW["GuardrailVerdict<br/>allowed = true"]
    MARK["guardrails.mark()<br/>write cooldown<br/>write idempotency key"]
    EXEC["Executor"]

    A --> B
    B --> C
    C -->|blocked| F
    C -->|pass| D
    D -->|blocked| F
    D -->|pass| E
    E -->|blocked| F
    E -->|pass| F
    F -->|yes| BLOCK
    F -->|no| ALLOW
    ALLOW --> MARK
    MARK --> EXEC
```

Guardrails run in cost order and short-circuit on the first blocker: cooldown, action counter, idempotency.

## Human Escalation State Machine

```mermaid
stateDiagram-v2
    [*] --> PENDING: enqueue escalation
    PENDING --> AWAITING_HUMAN: send attempt 1
    AWAITING_HUMAN --> RESOLVED: operator acknowledges
    AWAITING_HUMAN --> AWAITING_HUMAN: send attempt 2 at T+5 min
    AWAITING_HUMAN --> AWAITING_HUMAN: send attempt 3 at T+15 min
    AWAITING_HUMAN --> MANUAL_REQUIRED: all 3 attempts exhausted
    RESOLVED --> [*]
    MANUAL_REQUIRED --> [*]
```

## Gmail Escalation Flow

```mermaid
sequenceDiagram
    participant JOB as Decision Job
    participant Q as Escalation Queue
    participant W as Escalation Worker
    participant T as Email Templates
    participant G as Gmail SMTP
    participant O as Operator
    participant DB as Postgres

    JOB->>Q: enqueue(decision_id, anomaly_id, service_id)
    Q->>DB: persist PENDING
    W->>Q: list_due()
    W->>T: initial(escalation, decision, anomaly)
    T-->>W: Attempt 1 email
    W->>G: send notification
    W->>Q: record_attempt(sent)
    Q->>DB: AWAITING_HUMAN, next at T+5 min

    alt operator acknowledges
        O->>Q: ack(escalation_id, APPROVED / REJECTED)
        Q->>DB: RESOLVED
    else no response
        W->>Q: list_due() at T+5 min
        W->>T: reminder(...)
        W->>G: Attempt 2 reminder email
        W->>Q: record_attempt(sent)
        Q->>DB: next at T+15 min

        alt still no response
            W->>Q: list_due() at T+15 min
            W->>T: final_failure(...)
            W->>G: Attempt 3 final failure report
            W->>Q: record_attempt(sent)
            Q->>DB: MANUAL_REQUIRED
        end
    end
```

## Guardrail Details

| Guardrail | Default | Persistence | Behavior |
|---|---|---|---|
| Cooldown | 300 seconds | Postgres plus Redis or in-memory cache | Blocks another action on the same service inside the window. |
| Action counter | 3 actions per 60 minutes | Postgres `action_history` | Blocks when the service reaches its per-hour cap. |
| Idempotency | 24-hour TTL | Postgres plus Redis or in-memory cache | Blocks the same service, action, and anomaly intent from executing twice. |

## Code Map

| Responsibility | Implementation |
|---|---|
| Guardrail orchestration | `app/decision/guardrails/guardrails.py::check()`, `mark()` |
| Cooldown | `app/decision/guardrails/cooldown.py` |
| Action counter | `app/decision/guardrails/action_counter.py` |
| Idempotency | `app/decision/guardrails/idempotency.py` |
| Cache or store selection | `app/decision/guardrails/store.py` |
| Guardrail result models | `app/decision/guardrails/verdict.py` |
| Escalation queue | `app/decision/escalation/queue.py` |
| Escalation worker | `app/decision/escalation/worker.py` |
| Email templates | `app/decision/escalation/templates.py` |
| Approved execution | `app/decision/escalation/approval.py` |
| Gmail transport | `app/notifications/emailer.py::_send()` |
| Decision wiring | `app/decision/job.py` |

## Timing and Status

| Event | Time | Status |
|---|---|---|
| Attempt 1 initial email | `T+0` | `AWAITING_HUMAN` after send |
| Attempt 2 reminder email | `T+5 min` | `AWAITING_HUMAN` |
| Attempt 3 final failure report | `T+15 min` | `MANUAL_REQUIRED` |
| Operator acknowledgement | Any time before exhaustion | `RESOLVED` |

## Implementation Notes

- Guardrails are evaluated only for `AUTO_EXECUTE` decisions.
- A guardrail block changes the decision outcome to `BLOCK`.
- Every guardrail sub-check fails open on persistence errors; a temporary database failure does not block the pipeline.
- The escalation worker runs every 30 seconds by default.
- `ATTEMPT_2_DELAY_SEC` is 300 seconds and `ATTEMPT_3_DELAY_SEC` is 600 seconds.
- `max_attempts` defaults to 3.
- Escalation email uses the same Gmail SMTP transport as anomaly, decision, and execution notifications.
