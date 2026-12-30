import { existsSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import express from "express";
import { rateLimit } from "express-rate-limit";
import { createProxyMiddleware } from "http-proxy-middleware";
import { toNodeHandler } from "better-auth/node";
import { getMigrations } from "better-auth/db/migration";
import { auth, pool } from "./auth.js";

const PORT = Number(process.env.PORT ?? 8010);
const ML_BACKEND_URL = process.env.ML_BACKEND_URL ?? "http://localhost:8002";
const DECISION_ENGINE_URL = (process.env.DECISION_ENGINE_URL ?? "").replace(/\/$/, "");
const here = path.dirname(fileURLToPath(import.meta.url));
const STATIC_DIR = process.env.STATIC_DIR ? path.resolve(here, "..", process.env.STATIC_DIR) : null;

async function migrate() {
  const { toBeCreated, toBeAdded, runMigrations } = await getMigrations(auth.options);
  if (toBeCreated.length || toBeAdded.length) {
    console.log("auth: migrating", { toBeCreated, toBeAdded });
    await runMigrations();
  }
}

const app = express();
app.disable("x-powered-by");
app.set("trust proxy", 1);                       // Render terminates TLS in front of us

// Per client IP (behind Render's proxy, from X-Forwarded-For). Generous for a dashboard, which
// polls a few endpoints every few seconds, and tight enough to blunt scripted abuse of every route.
// Better Auth also limits its own sign-in and sign-up endpoints much more strictly.
app.use(rateLimit({
  windowMs: 60_000,
  limit: Number(process.env.RATE_LIMIT_PER_MINUTE ?? 600),
  standardHeaders: "draft-8",
  legacyHeaders: false,
}));

app.get("/healthz", async (_req, res) => {
  try {
    await pool.query("SELECT 1");
    res.json({ status: "ok" });
  } catch (err) {
    res.status(503).json({ status: "db unavailable", error: String(err.message ?? err) });
  }
});

// Better Auth reads the raw body itself: no body parser before it.
app.all("/api/auth/{*rest}", toNodeHandler(auth));

const c2Prefixes = [
  "/api/graph",
  "/api/decisions",
  "/api/anomalies",
  "/api/history",
  "/api/rules",
  "/api/settings",
  "/api/debug",
  "/api/escalations",
  "/api/shadow",
  "/api/executions",
  "/api/infra",
  "/api/app",
];

function isDecisionEngineRequest(pathname, req) {
  // Requests from the dashboard's C2 client (lib/api.ts) carry X-Decision-Engine: 1 so shared
  // paths like /api/services reach C2 rather than C1's identically named endpoint.
  if (req.headers["x-decision-engine"] === "1") return true;
  return c2Prefixes.some((p) => pathname === p || pathname.startsWith(`${p}/`));
}

if (DECISION_ENGINE_URL) {
  const toDecisionEngine = createProxyMiddleware({
    target: DECISION_ENGINE_URL,
    changeOrigin: true,
    pathFilter: isDecisionEngineRequest,
    logger: console,
  });
  app.use(toDecisionEngine);
}

const toBackend = createProxyMiddleware({
  target: ML_BACKEND_URL,
  changeOrigin: true,
  ws: true,
  pathFilter: ["/api/**", "/ws/**"],
  logger: console,
});
app.use(toBackend);

if (STATIC_DIR && existsSync(STATIC_DIR)) {
  app.use(express.static(STATIC_DIR, { index: false, maxAge: "1h" }));
  app.get("/{*rest}", (_req, res) => res.sendFile(path.join(STATIC_DIR, "index.html")));
  console.log("serving the dashboard from", STATIC_DIR);
}

await migrate();
const server = app.listen(PORT, () => {
  console.log(`SHARP web on :${PORT}, ml-backend at ${ML_BACKEND_URL}`);
  if (DECISION_ENGINE_URL) console.log(`decision-engine proxy at ${DECISION_ENGINE_URL}`);
});
server.on("upgrade", toBackend.upgrade);        // the dashboard's WebSocket
