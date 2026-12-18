# services\decision-engine\app\api\routes\decisions.py

"""
Decision endpoints.

    POST /api/decisions/evaluate/{anomaly_id}   run engine + save
    GET  /api/decisions/recent                   list recent decisions
    GET  /api/decisions/{decision_id}            get one decision
"""
from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, HTTPException, Query

from app.api.routes.mock_data import _anomaly, SERVICES
from app.integration.telemetry import build_telemetry
from app.decision.log import (
    build_decision,
    persist_decision,
    row_to_decision,
)
from app.persistence.postgres import postgres_store
from app.rules.classifier import classify
from app.rules.context import ContextBuilder
from app.rules.engine import rule_engine

log = logging.getLogger(__name__)
router = APIRouter(prefix="/api/decisions", tags=["decisions"])


# ─────────────────────────────────────────────────────────────────────
# POST — Evaluate a real anomaly, save to DB, return the decision
# ─────────────────────────────────────────────────────────────────────
@router.post("/evaluate/{anomaly_id}")
async def evaluate_anomaly(anomaly_id: str, save: bool = True):
    """
    Manually evaluate a mock anomaly through the Rule Engine + Severity +
    Action Selector, and (optionally) save the decision to Postgres.
    """
    # 1. Fetch the anomaly from Postgres (must have been captured already)
    anomaly = await postgres_store.get_anomaly(anomaly_id)
    if not anomaly:
        # Fallback: try to build from mock_data directly
        sid = _sid_from_anomaly_id(anomaly_id)
        if not sid or sid not in SERVICES:
            raise HTTPException(
                404,
                f"anomaly {anomaly_id} not found in DB and cannot be built from mock",
            )
        anomaly = _anomaly(sid)  # type: ignore[assignment]
        if not anomaly:
            raise HTTPException(
                404,
                f"service {sid} is currently healthy; no anomaly to evaluate",
            )

    sid = anomaly["service_id"]

    # 2. Fetch all recent anomalies so the classifier can see neighbors
    try:
        recent = await postgres_store.list_recent_anomalies(limit=50)
    except Exception:
        recent = []

    # 3. Build context (with recent anomalies so neighbor counting works)
    builder = ContextBuilder()
    builder.set_services_catalog(SERVICES)
    infra, app_data, telemetry_source = await build_telemetry(str(anomaly.get("id")), sid)
    ctx = builder.build(
        anomaly,
        infra=infra,
        app=app_data,
        recent_anomalies=recent,
    )
    classify(ctx)

    # 3. Evaluate rules
    candidates = rule_engine.evaluate(ctx)

    # 4. Build decision
    decision = build_decision(ctx, candidates)
    if decision is None:
        return {
            "ok": True,
            "anomaly_id": anomaly_id,
            "service_id": sid,
            "decision": None,
            "reason": "no rule matched this anomaly",
            "context": ctx.to_dict(),
            "telemetry_source": telemetry_source,
        }

    # 5. Save
    saved = False
    if save:
        saved = await persist_decision(decision)

    return {
        "ok": True,
        "anomaly_id": anomaly_id,
        "saved": saved,
        "decision": row_to_decision(decision.to_log_row()),
        "context": ctx.to_dict(),
        "telemetry_source": telemetry_source,
    }


# ─────────────────────────────────────────────────────────────────────
# GET — Fetch one decision
# ─────────────────────────────────────────────────────────────────────
@router.get("/recent")
async def recent_decisions(
    limit: int = Query(50, ge=1, le=500),
    service_id: str | None = None,
    policy_outcome: str | None = None,
):
    rows = await postgres_store.list_decisions(
        limit=limit,
        service_id=service_id,
        policy_outcome=policy_outcome,
    )
    return {
        "count": len(rows),
        "decisions": [row_to_decision(r) for r in rows],
    }


@router.get("/{decision_id}")
async def get_decision(decision_id: str):
    row = await postgres_store.get_decision(decision_id)
    if not row:
        raise HTTPException(404, f"decision {decision_id} not found")
    return row_to_decision(row)

@router.get("/incidents")
async def list_incidents():
    """Debug — show all service incident states."""
    return await postgres_store.get_all_incident_states()

# ─────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────
def _sid_from_anomaly_id(anomaly_id: str) -> str | None:
    """
    'ANM-auth_outage-auth-service' → 'auth-service'
    Works with our deterministic mock IDs: ANM-{scenario}-{service_id}
    """
    parts = anomaly_id.split("-")
    if len(parts) < 3 or parts[0] != "ANM":
        return None
    # scenario may contain hyphens (auth_outage → auth_outage; but
    # kafka_lag → kafka_lag; database_degraded → database_degraded)
    # service IDs contain hyphens too. So assume last 2 parts = service,
    # and everything between = scenario. But 2-part services like
    # "web-bff" break this. Safer: match against SERVICES keys.
    for sid in SERVICES.keys():
        if anomaly_id.endswith(sid):
            return sid
    return None

@router.get("/{decision_id}/rollback-preview")
async def rollback_preview(decision_id: str):
    row = await postgres_store.get_decision(decision_id)
    if not row:
        raise HTTPException(404, f"decision {decision_id} not found")
    from app.decision.job import _inverse_action
    inv = _inverse_action(str(row.get("action") or ""))
    comps = await postgres_store.list_compensations(decision_id)
    vers = await postgres_store.list_decision_verifications(decision_id)
    return {"decision_id": decision_id, "action": row.get("action"), "compensation_action": inv,
            "can_rollback": inv is not None, "compensations": comps, "verifications": vers}


@router.post("/{decision_id}/rollback")
async def rollback_decision(decision_id: str, reason: str = "manual rollback"):
    row = await postgres_store.get_decision(decision_id)
    if not row:
        raise HTTPException(404, f"decision {decision_id} not found")
    from app.decision.job import _inverse_action
    inv = _inverse_action(str(row.get("action") or ""))
    if not inv:
        raise HTTPException(400, f"action {row.get('action')} is not reversible")
    existing = await postgres_store.list_compensations(decision_id)
    if any(c.get("status") in {"SUCCESS", "DRY_RUN"} and c.get("compensation_action") == inv for c in existing):
        return {"ok": True, "decision_id": decision_id, "status": "ALREADY_COMPENSATED", "compensations": existing}
    from app.decision.models import Decision
    from app.rules.models import ActionType
    from app.decision.executor import get_executor
    ctx = row.get("context") or {}
    if isinstance(ctx, str):
        import json as _json
        try:
            ctx = _json.loads(ctx)
        except Exception:
            ctx = {}
    dec = Decision(
        decision_id=decision_id,
        anomaly_id=str(row.get("anomaly_id") or ""),
        service_id=str(row.get("service_id") or ""),
        rule_id=str(row.get("rule_id") or "manual"),
        rule_version=int(row.get("rule_version") or 1),
        action=ActionType(inv),
        action_params=(row.get("action_params") or {}) if isinstance(row.get("action_params"), dict) else {},
        detection_conf=float(row.get("detection_conf") or 0),
        rule_conf=float(row.get("rule_conf") or 0),
        final_conf=float(row.get("final_conf") or 0),
        severity=ctx.get("severity") or {"base_severity":0,"centrality":1,"blast_factor":1,"effective_severity":0,"base_risk":row.get("base_risk") or "LOW","severity_label":"LOW"},
        base_risk=str(row.get("base_risk") or "LOW"),
        blast_factor=float(row.get("blast_factor") or 1.0),
        centrality=float(row.get("centrality") or 1.0),
        guardrails={}, selection={}, service_health=ctx.get("service_health") or {},
        anomaly_kind=str(ctx.get("kind") or "unknown"), upstream=ctx.get("upstream") or [],
        downstream=ctx.get("downstream") or [], blast_members=ctx.get("blast_members") or [],
        policy_outcome=row.get("policy_outcome"), policy_reason=f"manual rollback: {reason}",
    )
    result = await get_executor().execute(dec)
    await postgres_store.save_execution({**result.to_dict(), "decision_id": decision_id, "message": f"MANUAL ROLLBACK {inv}: {result.message}"})
    await postgres_store.save_compensation({
        "decision_id": decision_id,
        "anomaly_id": row.get("anomaly_id"),
        "service_id": row.get("service_id"),
        "original_action": row.get("action"),
        "compensation_action": inv,
        "reason": reason,
        "actor": "manual",
        "status": result.status.value,
        "detail": result.to_dict(),
    })
    return {"ok": result.status.value in {"SUCCESS","DRY_RUN"}, "decision_id": decision_id, "compensation_action": inv, "result": result.to_dict()}
