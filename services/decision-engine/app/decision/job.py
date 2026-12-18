# services/decision-engine/app/decision/job.py
"""
Decision pipeline.

Scalability (doc section 7):
- Bounded async queue + worker pool decouple ingestion from processing.
- Sticky shard routing by service_id keeps one service's decisions on one shard.
- Backpressure: when queue is full, oldest low-priority item is dropped.
- Metrics expose queue depth/latency/drop counts.

Safety/rollback:
- Decision-generation failures are persisted as ERROR decisions (no silent drop).
- Failed reversible executions trigger one compensation attempt.
- Successful executions are verified after a delay; ineffective actions escalate.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import logging
from collections import deque
from datetime import datetime, timezone
from time import perf_counter
from typing import Any

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from app.config import settings
from app.decision.executor import ExecutionStatus, get_executor
from app.decision.log import build_decision, persist_decision
from app.integration.catalog import catalog_for_anomaly
from app.integration.telemetry import build_telemetry
from app.persistence.postgres import postgres_store
from app.rules.classifier import classify
from app.rules.context import ContextBuilder
from app.rules.engine import rule_engine

log = logging.getLogger(__name__)

_QUEUE: asyncio.Queue[dict[str, Any]] | None = None
_WORKERS: list[asyncio.Task] = []
_METRICS: dict[str, Any] = {
    "enqueued": 0,
    "processed": 0,
    "dropped": 0,
    "failed": 0,
    "compensations": 0,
    "verifications": 0,
    "queue_depth": 0,
    "last_latency_ms": 0.0,
}
_SEEN: set[str] = set()


def metrics() -> dict[str, Any]:
    q = _QUEUE
    return {**_METRICS, "queue_depth": q.qsize() if q else 0, "workers": len(_WORKERS),
            "shard_id": getattr(settings, "DECISION_SHARD_ID", 0),
            "shard_count": getattr(settings, "DECISION_SHARD_COUNT", 1)}


def _decode_json(value):
    if isinstance(value, str):
        try:
            return json.loads(value)
        except (ValueError, TypeError):
            return {}
    return value or {}


def _ms(start: float) -> float:
    return round((perf_counter() - start) * 1000.0, 3)


def _owns_shard(service_id: str) -> bool:
    n = max(1, int(getattr(settings, "DECISION_SHARD_COUNT", 1) or 1))
    shard = int(getattr(settings, "DECISION_SHARD_ID", 0) or 0)
    h = int(hashlib.sha256(service_id.encode("utf-8")).hexdigest(), 16)
    return (h % n) == shard


def _priority(anomaly: dict[str, Any]) -> int:
    sev = str(anomaly.get("severity") or "").lower()
    return {"critical": 3, "high": 2, "medium": 1, "low": 0}.get(sev, 0)


async def _enqueue(anomaly: dict[str, Any]) -> None:
    global _QUEUE
    if _QUEUE is None:
        return
    aid = str(anomaly.get("id") or "")
    sid = str(anomaly.get("service_id") or "")
    if not aid or not sid or aid in _SEEN or not _owns_shard(sid):
        return
    if _QUEUE.full():
        # backpressure: drop oldest low-priority queued item
        dropped = None
        kept: deque[dict[str, Any]] = deque()
        while not _QUEUE.empty():
            item = _QUEUE.get_nowait()
            if dropped is None and _priority(item) <= _priority(anomaly):
                dropped = item
            else:
                kept.append(item)
        for item in kept:
            _QUEUE.put_nowait(item)
        if dropped is None:
            _METRICS["dropped"] += 1
            log.warning("Pipeline queue full; dropped incoming anomaly %s", aid)
            return
        _METRICS["dropped"] += 1
        _SEEN.discard(str(dropped.get("id")))
        log.warning("Pipeline queue full; dropped lower-priority anomaly %s for %s", dropped.get("id"), aid)
    await _QUEUE.put(anomaly)
    _SEEN.add(aid)
    _METRICS["enqueued"] += 1


async def poll_and_decide():
    try:
        window = getattr(settings, "DECISION_WINDOW_SEC", 300)
        anomalies = await postgres_store.get_anomalies_without_decisions(
            window_sec=window, limit=30, backfill_max_age_sec=None,
        )
        for anomaly in anomalies:
            await _enqueue(anomaly)
    except Exception:
        log.exception("Pipeline: poll_and_decide crashed")


async def _save_error_decision(anomaly: dict[str, Any], err: Exception, stage: str) -> None:
    try:
        import secrets
        now = datetime.now(timezone.utc)
        await postgres_store.save_decision({
            "id": f"DEC-{now.strftime('%Y%m%d-%H%M%S')}-{secrets.token_hex(3)}",
            "anomaly_id": anomaly.get("id"),
            "service_id": anomaly.get("service_id"),
            "rule_id": None,
            "rule_version": None,
            "action": "NOOP",
            "action_params": {"error_stage": stage},
            "detection_conf": float(anomaly.get("confidence") or 0.0),
            "rule_conf": 0.0,
            "final_conf": 0.0,
            "base_risk": "LOW",
            "blast_factor": 1.0,
            "centrality": 1.0,
            "effective_severity": 0.0,
            "policy_outcome": "ERROR",
            "policy_reason": f"{stage}: {type(err).__name__}: {err}"[:500],
            "context": {"error": str(err), "stage": stage},
        })
    except Exception:
        log.exception("Pipeline: failed to persist ERROR decision for %s", anomaly.get("id"))


def _inverse_action(action: str) -> str | None:
    return {
        "SCALE_UP": "SCALE_DOWN",
        "SCALE_DOWN": "SCALE_UP",
        "OPEN_CIRCUIT": "CLOSE_CIRCUIT",
        "CLOSE_CIRCUIT": "OPEN_CIRCUIT",
    }.get(action)


async def _compensate(decision, anomaly: dict[str, Any], reason: str, actor: str = "system") -> None:
    inverse = _inverse_action(decision.action.value)
    if not inverse:
        return
    from app.decision.models import Decision
    from app.rules.models import ActionType
    comp = Decision(**{**decision.model_dump(), "decision_id": f"{decision.decision_id}-COMP",
                       "action": ActionType(inverse), "policy_outcome": None,
                       "policy_reason": f"compensation: {reason}"})
    result = await get_executor().execute(comp)
    _METRICS["compensations"] += 1
    try:
        await postgres_store.save_execution({**result.to_dict(), "decision_id": decision.decision_id,
                                             "message": f"COMPENSATION {inverse}: {result.message}"})
        await postgres_store.save_compensation({
            "decision_id": decision.decision_id,
            "anomaly_id": anomaly.get("id"),
            "service_id": decision.service_id,
            "original_action": decision.action.value,
            "compensation_action": inverse,
            "reason": reason,
            "actor": actor,
            "status": result.status.value,
            "detail": result.to_dict(),
        })
    except Exception:
        log.exception("Pipeline: failed to record compensation for %s", decision.decision_id)


async def _verify_after_delay(decision, anomaly: dict[str, Any], before_score: float | None) -> None:
    delay = max(15, int(getattr(settings, "DECISION_VERIFY_DELAY_SEC", 120) or 120))
    await asyncio.sleep(delay)
    _METRICS["verifications"] += 1
    try:
        from app.integration.component1 import by_service, fetch_services
        states = by_service(await fetch_services(timeout=3.0))
        st = states.get(decision.service_id) or {}
        after = st.get("anomalyScore")
        after_f = float(after) if after is not None else None
        improved = before_score is not None and after_f is not None and after_f < before_score - 0.05
        worsened = before_score is not None and after_f is not None and after_f > before_score + 0.05
        status = "IMPROVED" if improved else ("WORSENED" if worsened else "NO_IMPROVEMENT")
        await postgres_store.save_decision_verification({
            "decision_id": decision.decision_id,
            "anomaly_id": str(anomaly.get("id")),
            "service_id": decision.service_id,
            "action": decision.action.value,
            "status": status,
            "observed_score": after_f,
            "previous_score": before_score,
            "note": "post-execution verification",
            "detail": {"component1": st},
        })
        if status in {"WORSENED", "NO_IMPROVEMENT"} and decision.action.value in {"SCALE_UP", "SCALE_DOWN", "OPEN_CIRCUIT", "CLOSE_CIRCUIT"}:
            await _compensate(decision, anomaly, f"verification:{status}", actor="verifier")
    except Exception:
        log.exception("Pipeline: verification failed for %s", decision.decision_id)


async def _process_anomaly(anomaly: dict[str, Any]) -> None:
    sid = anomaly.get("service_id")
    if not sid:
        return
    t_total = perf_counter()
    timings: dict[str, float] = {}
    try:
        catalog = catalog_for_anomaly(anomaly)
        detected = anomaly.get("detected_at")
        if hasattr(detected, "tzinfo"):
            if detected.tzinfo is None:
                detected = detected.replace(tzinfo=timezone.utc)
            timings["queue_ms"] = round((datetime.now(timezone.utc) - detected).total_seconds() * 1000.0, 3)

        t0 = perf_counter()
        infra, app_data, telemetry_source = await build_telemetry(str(anomaly.get("id")), sid)
        timings["telemetry_ms"] = _ms(t0)

        t0 = perf_counter()
        builder = ContextBuilder()
        builder.set_services_catalog(catalog)
        ctx = builder.build(anomaly, infra=infra, app=app_data, recent_anomalies=[anomaly])
        timings["context_ms"] = _ms(t0)

        t0 = perf_counter(); classify(ctx); timings["classify_ms"] = _ms(t0)
        t0 = perf_counter(); candidates = rule_engine.evaluate(ctx); timings["rules_ms"] = _ms(t0)

        if not candidates:
            import secrets
            now = datetime.now(timezone.utc)
            await postgres_store.save_decision({
                "id": f"DEC-{now.strftime('%Y%m%d-%H%M%S')}-{secrets.token_hex(3)}",
                "anomaly_id": anomaly.get("id"), "service_id": sid,
                "rule_id": None, "rule_version": None, "action": "NOOP", "action_params": {},
                "detection_conf": float(anomaly.get("confidence", 0.0)), "rule_conf": 0.0, "final_conf": 0.0,
                "base_risk": "LOW", "blast_factor": ctx.blast_factor, "centrality": ctx.centrality,
                "effective_severity": 0.0, "policy_outcome": "NO_RULE_MATCHED",
                "policy_reason": f"no rule matched {ctx.kind} anomaly for {sid}",
                "context": {**ctx.to_dict(), "timings": timings},
            })
            return

        from app.decision.action_selector import select_recovery_action
        t0 = perf_counter(); recovery_action = select_recovery_action(candidates, sid); timings["selection_ms"] = _ms(t0)
        if recovery_action is None:
            return
        t0 = perf_counter(); decision = build_decision(ctx, candidates); timings["severity_ms"] = _ms(t0)
        if decision is None:
            return

        from app.decision.validation import validate
        t0 = perf_counter(); validation = await validate(recovery_action, ctx); timings["validation_ms"] = _ms(t0)
        decision.policy_outcome = validation.outcome
        decision.policy_reason = validation.reason

        from app.decision.models import PolicyOutcome
        from app.decision.guardrails import check as guardrails_check, mark as guardrails_mark
        if validation.outcome == PolicyOutcome.AUTO_EXECUTE:
            t0 = perf_counter()
            verdict = await guardrails_check(recovery_action, str(anomaly.get("id")))
            if not verdict.allowed:
                decision.policy_outcome = PolicyOutcome.BLOCK
                decision.policy_reason = f"guardrail blocked: {verdict.reason}"
            else:
                await guardrails_mark(recovery_action, str(anomaly.get("id")), decision.decision_id)
            timings["guardrails_ms"] = _ms(t0)

        decision.timings = timings
        component1 = _decode_json(anomaly.get("features"))
        if component1:
            decision.component1 = {**component1, "telemetry_source": telemetry_source}

        saved = await persist_decision(decision)
        if not saved:
            return

        if decision.policy_outcome == PolicyOutcome.AUTO_EXECUTE:
            result = await get_executor().execute(decision)
            log.info("Pipeline: EXECUTED %s -> %s status=%s", anomaly.get("id"), decision.action.value, result.status.value)
            try:
                await postgres_store.save_execution(result.to_dict())
            except Exception:
                log.exception("Pipeline: save_execution failed")
            try:
                outcome_map = {ExecutionStatus.SUCCESS: "SUCCESS", ExecutionStatus.DRY_RUN: "NEUTRAL",
                               ExecutionStatus.SKIPPED: "NEUTRAL", ExecutionStatus.NOT_IMPLEMENTED: "NEUTRAL",
                               ExecutionStatus.FAILED: "FAILED"}
                await postgres_store.record_action_outcome(
                    decision_id=decision.decision_id, service_id=decision.service_id,
                    action=decision.action.value, outcome=outcome_map.get(result.status, "UNKNOWN"))
            except Exception:
                log.exception("Pipeline: record_action_outcome failed")
            try:
                from app.notifications.emailer import notify_execution_result
                await notify_execution_result({"decision_id": decision.decision_id, "anomaly_id": str(anomaly.get("id")),
                                               "service_id": sid, "action": decision.action.value}, result.to_dict(), anomaly)
            except Exception:
                log.exception("notify_execution_result failed for %s", anomaly.get("id"))

            if result.status == ExecutionStatus.FAILED:
                await _compensate(decision, anomaly, f"execution_failed:{result.message}")
            elif result.status == ExecutionStatus.SUCCESS:
                before = float(anomaly.get("anomaly_score") or 0.0)
                asyncio.create_task(_verify_after_delay(decision, anomaly, before))

        elif decision.policy_outcome == PolicyOutcome.SHADOW_MODE:
            if validation.shadow_payload:
                try:
                    await postgres_store.save_shadow_record(validation.shadow_payload)
                except Exception:
                    log.exception("Pipeline: save_shadow_record failed")
        elif decision.policy_outcome == PolicyOutcome.HUMAN_LOOP:
            if validation.escalation_payload:
                from app.decision.escalation.queue import EscalationQueue
                queue = EscalationQueue(postgres_store)
                await queue.enqueue(
                    decision_id=decision.decision_id, anomaly_id=str(anomaly.get("id")),
                    service_id=sid, payload=validation.escalation_payload,
                )
            try:
                from app.notifications.emailer import notify_decision_made
                await notify_decision_made(decision.to_log_row(), anomaly)
            except Exception:
                log.exception("notify_decision_made failed for %s", anomaly.get("id"))
        elif decision.policy_outcome in {PolicyOutcome.BLOCK, PolicyOutcome.NO_RULE_MATCHED}:
            try:
                from app.notifications.emailer import notify_decision_made
                await notify_decision_made(decision.to_log_row(), anomaly)
            except Exception:
                pass

        log.info("Pipeline: %s -> %s/%s conf=%.3f sev=%.3f",
                 anomaly.get("id"), decision.action.value,
                 decision.policy_outcome.value if decision.policy_outcome else "?", decision.final_conf,
                 decision.severity.effective_severity)
    except Exception as e:
        _METRICS["failed"] += 1
        log.exception("Pipeline: error processing anomaly %s", anomaly.get("id"))
        await _save_error_decision(anomaly, e, "process_anomaly")
    finally:
        _METRICS["processed"] += 1
        _METRICS["last_latency_ms"] = _ms(t_total)
        _SEEN.discard(str(anomaly.get("id")))


async def _worker(worker_id: int) -> None:
    assert _QUEUE is not None
    log.info("Decision worker %s started", worker_id)
    while True:
        anomaly = await _QUEUE.get()
        try:
            await _process_anomaly(anomaly)
        finally:
            _QUEUE.task_done()


def start_decision_pipeline(scheduler: AsyncIOScheduler):
    global _QUEUE, _WORKERS
    maxsize = max(10, int(getattr(settings, "DECISION_QUEUE_MAXSIZE", 200) or 200))
    workers = max(1, int(getattr(settings, "DECISION_WORKERS", 4) or 4))
    _QUEUE = asyncio.Queue(maxsize=maxsize)
    _WORKERS = [asyncio.create_task(_worker(i)) for i in range(workers)]
    scheduler.add_job(poll_and_decide, "interval", seconds=settings.DECISION_POLL_INTERVAL_SEC,
                      id="decision_pipeline", replace_existing=True, max_instances=1)
    log.info("Decision pipeline scheduled (poll=%ss, workers=%s, queue=%s, shard=%s/%s)",
             settings.DECISION_POLL_INTERVAL_SEC, workers, maxsize,
             getattr(settings, "DECISION_SHARD_ID", 0), getattr(settings, "DECISION_SHARD_COUNT", 1))
