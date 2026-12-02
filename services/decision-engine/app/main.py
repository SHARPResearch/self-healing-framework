# services\decision-engine\app\main.py
# from fastapi import FastAPI
# from fastapi.middleware.cors import CORSMiddleware
# from app.api.routes import graph, health, mock_data
# from app.topology.sources.static_source import load_static_topology

# app = FastAPI(title="Decision Engine — Dependency Graph Manager")

# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=["*"],
#     allow_methods=["*"],
#     allow_headers=["*"],
# )

# app.include_router(graph.router)
# app.include_router(health.router)
# app.include_router(mock_data.router)


# @app.on_event("startup")
# async def startup():
#     load_static_topology("seeds/topology.yaml")
#     print("✅ Topology loaded from seeds/topology.yaml")

import logging
import threading
import webbrowser
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from app.config import settings
from app.api.routes import (
    graph, health, mock_data, anomaly_evidence, telemetry_history,
)
from app.topology.sources.static_source import load_static_topology
from app.persistence.postgres import postgres_store
from app.persistence.timescale import timescale_store
from app.persistence.neo4j import neo4j_store
from app.persistence.migrate import run_migrations
from app.ingestion.telemetry_puller import start_telemetry_puller, pull_once
from app.ingestion.anomaly_sink import start_anomaly_sink, resume_pending_snapshots
from app.decision.job import start_decision_pipeline
from app.api.routes import (
    graph, health, mock_data, anomaly_evidence, telemetry_history,
    rules, decisions,  escalations, shadow, executions,                                   
)
from app.api.routes import settings as settings_routes
from app.core.runtime_settings import runtime_settings
from app.rules.registry import rule_registry    
from app.decision.escalation.worker import start_escalation_worker
from app.decision.shadow_observer import start_shadow_observer

# Pick the executor based on KUBERNETES_DRY_RUN
from app.decision.executor import get_executor
from app.decision import executor as executor_mod

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
log = logging.getLogger("decision-engine")

scheduler = AsyncIOScheduler()


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings.validate()

    log.info("Connecting to Neon (anomaly_db)")
    await postgres_store.connect()

    log.info("Connecting to Tiger Cloud (telemetry_db)")
    await timescale_store.connect()

    log.info("Connecting to Neo4j Aura")
    try:
        await neo4j_store.connect()
    except Exception as e:
        log.warning("Neo4j unavailable (%s) — dependency graph will be empty", e)

    try:
        await run_migrations()
    except Exception as e:
        log.warning("Migrations failed (%s) — some tables may be missing", e)

    # ★ Runtime settings — load DB overrides BEFORE any job is scheduled so
    #   the first job registration uses the operator's values, not env defaults.
    await runtime_settings.load()

    # Dependency graph: Component 1 is the authority (GET /api/topology); the
    # seeded graph is only a fallback for when it is not up yet. The refresh
    # job below upgrades to Component 1's graph as soon as it answers, so boot
    # order does not matter.
    from app.integration.topology import load_topology, start_topology_refresh

    topology_source = await load_topology()
    log.info("Dependency topology loaded from %s", topology_source)

    # ★ BATCH 1 — seed rules (first boot only) then load into memory
    inserted = await rule_registry.seed_if_empty()
    if inserted:
        log.info("Seeded %d starter rules", inserted)
    await rule_registry.load_from_db()
    log.info("RuleRegistry ready (%d rules)", rule_registry.count())

    # Push topology to Neo4j so Aura is populated
    from app.core.graph_store import GraphStore
    snapshot = GraphStore().snapshot()
    try:
        await neo4j_store.upsert_graph(
            nodes=[
                {
                    "id": n.id, "name": n.name, "namespace": n.namespace,
                    "criticality": n.criticality, "health": n.health,
                }
                for n in snapshot.nodes
            ],
            edges=[
                {
                    "source": e.source, "target": e.target,
                    "strength": e.strength, "protocol": e.protocol,
                }
                for e in snapshot.edges
            ],
        )
        log.info("Topology pushed to Neo4j (%d nodes, %d edges)",
                 len(snapshot.nodes), len(snapshot.edges))
    except Exception as e:
        log.warning("Could not push topology to Neo4j (%s) — graph page will be empty", e)

    executor_mod.executor = get_executor()
    log.info(
        "Executor: %s (dry_run=%s)",
        type(executor_mod.executor).__name__,
        getattr(settings, "KUBERNETES_DRY_RUN", True),
    )

    scheduler.start()
    start_topology_refresh(scheduler)
    start_telemetry_puller(scheduler)
    start_anomaly_sink(scheduler)
    start_decision_pipeline(scheduler)
    start_escalation_worker(scheduler)
    start_shadow_observer(scheduler)

    # Let runtime settings reschedule these jobs when intervals change live.
    runtime_settings.bind_scheduler(scheduler)

    await resume_pending_snapshots(scheduler)
    await pull_once()

    log.info("✅ Decision Engine startup complete")

    if settings.OPEN_DOCS:
        docs_url = settings.DOCS_BASE_URL.rstrip("/") + "/docs"
        threading.Thread(
            target=webbrowser.open, args=(docs_url,), daemon=True
        ).start()
        log.info("Opening Swagger UI: %s", docs_url)

    yield

    log.info("Shutting down…")
    scheduler.shutdown(wait=False)
    await postgres_store.close()
    await timescale_store.close()
    try:
        await neo4j_store.close()
    except Exception:
        pass

app = FastAPI(
    title="Decision Engine — Cloud (Neon + Tiger + Aura)",
    version="0.1.0",
    description=(
        "SHARP's decision engine: ingests telemetry and anomalies, evaluates the "
        "hybrid rule set, and produces remediation decisions.\n\n"
        "**Interactive API checker**\n\n"
        "- Swagger UI: [`/docs`](/docs) — try every endpoint live (send real requests).\n"
        "- ReDoc: [`/redoc`](/redoc) — clean read-only reference.\n"
        "- Raw schema: [`/openapi.json`](/openapi.json).\n\n"
        "Rule write endpoints accept an optional `X-Actor` header to attribute the "
        "change in the rule audit log (defaults to `unknown`)."
    ),
    openapi_tags=[
        {"name": "rules", "description": "Hybrid rule management: list, inspect, customize, toggle, create, validate and delete rules (default/custom/template)."},
        {"name": "settings", "description": "Runtime-engine tunables: poll intervals, snapshot windows, notification toggles. Premium-only keys are gated per-actor."},
        {"name": "decisions", "description": "Decision log and one-off evaluation of an anomaly against the rule set."},
        {"name": "anomalies", "description": "Persisted anomaly events, their evidence bundles, and the decision join."},
        {"name": "graph", "description": "Service dependency graph, centrality and blast-radius queries."},
        {"name": "history", "description": "Historical infra/app telemetry snapshots per service or anomaly."},
        {"name": "mock", "description": "Mock/simulation endpoints used by the frontend when the live stack is unavailable."},
        {"name": "health", "description": "Liveness probe."},
    ],
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(graph.router)
app.include_router(health.router)
app.include_router(mock_data.router)
app.include_router(anomaly_evidence.router)
app.include_router(telemetry_history.router)
app.include_router(rules.router)  
# Order matters: decisions.router owns the catch-all GET /api/decisions/{decision_id},
# so escalations and shadow must be registered BEFORE it or the wildcard swallows
# /api/decisions/escalations and /api/decisions/shadow and answers 404 instead.
app.include_router(escalations.router)
app.include_router(shadow.router)
app.include_router(decisions.router)
app.include_router(settings_routes.router)
app.include_router(executions.router)      

# Expose the scheduler for runtime rescheduling (settings, diagnostics).
app.state.scheduler = scheduler

@app.get("/api/debug/buffer")
async def debug_buffer():
    from app.ingestion.ring_buffer import ring_buffer
    return ring_buffer.stats()


@app.get("/api/debug/db")
async def debug_db():
    async with postgres_store.pool.acquire() as conn:
        anomaly_count = await conn.fetchval("SELECT COUNT(*) FROM anomaly_events")
    async with timescale_store.pool.acquire() as conn:
        infra_count = await conn.fetchval("SELECT COUNT(*) FROM infra_snapshots")
        app_count = await conn.fetchval("SELECT COUNT(*) FROM app_snapshots")
    return {
        "anomalies": anomaly_count,
        "infra_snapshots": infra_count,
        "app_snapshots": app_count,
    }