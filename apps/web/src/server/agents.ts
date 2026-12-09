import { and, desc, eq, gte, inArray, sql } from "drizzle-orm";
import { db } from "@/db";
import {
  agentProposals, agentToolCalls, assets, comments, conditionEvents, failureCodes, signalSamples, signals, workOrders,
} from "@/db/schema";
import { assertCan, can, ROLES } from "./authz";
import { ApiError, type Ctx } from "./core";
import { audit } from "./kernel";
import { notifyRoles } from "./notify";
import { DEFAULT_MATRIX, TOOL_META, type Level, type Risk } from "./policy";
import { getSetting, putSetting } from "./settings";
import { OPEN_STATUSES } from "./workflow";
import { createWorkOrderTx } from "./workorders";

type Matrix = Record<string, Record<Risk, Level>>;
export type ProposalMeta = { title: string; summary: string; rationale: string[]; evidence: Record<string, unknown>[]; confidence: number; sourceType?: string; sourceId?: string };
export type GatewayResult = {
  outcome: "executed" | "proposed" | "denied" | "dry_run" | "error";
  level: Level;
  reason?: string;
  data?: unknown;
  proposalId?: string;
};

export const getMatrix = (tenantId: string) => getSetting<Matrix>(tenantId, "agent.autonomy", DEFAULT_MATRIX);
export const isKilled = async (tenantId: string) => (await getSetting<{ on: boolean }>(tenantId, "agent.kill", { on: false })).on;

type HandlerCtx = { agentId: string; approvedBy?: string };
type Input = Record<string, unknown>;

const HANDLERS: Record<string, (ctx: Ctx, input: Input, h: HandlerCtx) => Promise<unknown>> = {
  "assets.get": async (ctx, i) => {
    const code = String(i.code ?? "").trim();
    const [a] = await db
      .select()
      .from(assets)
      .where(and(eq(assets.tenantId, ctx.tenantId), code ? sql`upper(${assets.code}) = ${code.toUpperCase()}` : eq(assets.id, String(i.id))));
    if (!a) return null;
    return { id: a.id, code: a.code, name: a.name, classCode: a.classCode, criticality: a.criticality, status: a.status };
  },
  "workorders.search": async (ctx, i) => {
    const conds = [eq(workOrders.tenantId, ctx.tenantId)];
    if (i.assetId) conds.push(eq(workOrders.assetId, String(i.assetId)));
    if (i.status === "open" || i.status === "overdue") conds.push(inArray(workOrders.status, OPEN_STATUSES));
    else if (i.status === "completed") conds.push(inArray(workOrders.status, ["completed", "closed"]));
    if (i.status === "overdue") conds.push(sql`${workOrders.dueAt} < now()`);
    return db
      .select({ id: workOrders.id, number: workOrders.number, title: workOrders.title, status: workOrders.status, priority: workOrders.priority, assetCode: assets.code, dueAt: workOrders.dueAt })
      .from(workOrders)
      .innerJoin(assets, eq(assets.id, workOrders.assetId))
      .where(and(...conds))
      .orderBy(desc(workOrders.createdAt))
      .limit(10);
  },
  "signals.latest": async (ctx, i) =>
    db
      .select({ name: signals.name, value: signals.lastValue, unit: signals.unit, warnHigh: signals.warnHigh, alarmHigh: signals.alarmHigh })
      .from(signals)
      .where(and(eq(signals.tenantId, ctx.tenantId), eq(signals.assetId, String(i.assetId)))),
  "notification.send": async (ctx, i) => {
    await db.transaction((tx) => notifyRoles(tx, ctx.tenantId, [String(i.role) as (typeof ROLES)[number]], { title: String(i.title), body: i.body ? String(i.body) : undefined, href: i.href ? String(i.href) : undefined }));
    return { sent: true };
  },
  "workorder.create_draft": async (ctx, i, h) =>
    db.transaction(async (tx) => {
      const wo = await createWorkOrderTx(tx, ctx, {
        assetId: String(i.assetId), title: String(i.title), description: i.description ? String(i.description) : null,
        type: i.type ? String(i.type) : "corrective", priority: Number(i.priority ?? 3), createdBy: null,
        sourceEventId: i.sourceEventId ? String(i.sourceEventId) : null, actor: { type: "agent", id: h.agentId },
      });
      await tx.insert(comments).values({
        tenantId: ctx.tenantId, entityType: "work_order", entityId: wo.id, authorType: "agent", authorId: null,
        body: `Drafted by ${h.agentId}${h.approvedBy ? " and approved by a human" : ""}. ${i.rationale ? String(i.rationale) : ""}`.trim(),
      });
      if (i.sourceEventId) {
        await tx.update(conditionEvents).set({ status: "converted", workOrderId: wo.id }).where(eq(conditionEvents.id, String(i.sourceEventId)));
      }
      return { id: wo.id, number: wo.number };
    }),
};

function validate(tool: string, i: Input): string | null {
  const s = (k: string) => typeof i[k] === "string" && (i[k] as string).trim().length > 0;
  switch (tool) {
    case "assets.get": return s("code") || s("id") ? null : "code or id required";
    case "signals.latest": return s("assetId") ? null : "assetId required";
    case "notification.send": return s("title") && ROLES.includes(i.role as never) ? null : "valid role and title required";
    case "workorder.create_draft": {
      if (!s("assetId") || !s("title") || String(i.title).trim().length < 3) return "assetId and title (≥3 chars) required";
      if (![1, 2, 3, 4].includes(Number(i.priority ?? 3))) return "priority must be 1-4";
      return null;
    }
    default: return null;
  }
}

async function logCall(ctx: Ctx, agentId: string, tool: string, level: Level, outcome: string, dryRun: boolean, input: Input, reason?: string) {
  const risk = TOOL_META[tool]?.risk ?? null;
  await db.transaction(async (tx) => {
    await tx.insert(agentToolCalls).values({ tenantId: ctx.tenantId, agentId, tool, riskClass: risk, level, outcome, dryRun, reason: reason ?? null, input, traceId: ctx.traceId });
    if (risk !== "R0") {
      await audit(tx, ctx, { actorId: agentId, actorType: "agent", action: `agent.tool.${outcome}`, entityType: "tool", entityId: tool, payload: { reason: reason ?? null, onBehalfOf: ctx.user.id, dryRun } });
    }
  });
}

/** MCP-style tool gateway: deny-by-default policy, kill switch, permission parity, rate limit, dry-run, audit (ADR-0007). */
export async function callTool(
  ctx: Ctx,
  agentId: string,
  tool: string,
  input: Input,
  opts: { dryRun?: boolean; service?: boolean; meta?: ProposalMeta } = {},
): Promise<GatewayResult> {
  const dryRun = !!opts.dryRun;
  const deny = async (reason: string, level: Level = "deny"): Promise<GatewayResult> => {
    await logCall(ctx, agentId, tool, level, "denied", dryRun, input, reason);
    return { outcome: "denied", level, reason };
  };
  const meta = TOOL_META[tool];
  if (!meta) return deny("unknown_tool");
  if (await isKilled(ctx.tenantId)) return deny("kill_switch");
  const matrix = await getMatrix(ctx.tenantId);
  const level: Level = matrix[agentId]?.[meta.risk] ?? "deny";
  if (level === "deny") return deny("policy_deny");
  if (!opts.service && !can(ctx.user.role, meta.scope)) return deny("permission_parity", level);
  const [{ n }] = await db
    .select({ n: sql<number>`count(*)::int` })
    .from(agentToolCalls)
    .where(and(eq(agentToolCalls.tenantId, ctx.tenantId), eq(agentToolCalls.agentId, agentId), gte(agentToolCalls.createdAt, new Date(Date.now() - 60_000))));
  if (n >= 60) return deny("rate_limited", level);
  const bad = validate(tool, input);
  if (bad) {
    await logCall(ctx, agentId, tool, level, "error", dryRun, input, bad);
    return { outcome: "error", level, reason: bad };
  }
  if (level === "inform" && meta.risk !== "R0") return deny("inform_only", level);

  if (dryRun) {
    await logCall(ctx, agentId, tool, level, "dry_run", true, input);
    return { outcome: "dry_run", level, data: { tool, risk: meta.risk, wouldDo: level === "act" || meta.risk === "R0" ? "execute" : "create proposal", input } };
  }

  const handler = HANDLERS[tool];
  if (!handler) return deny("not_implemented", level);

  if (level === "propose" && meta.risk !== "R0") {
    const m = opts.meta ?? { title: `${agentId}: ${tool}`, summary: meta.description, rationale: [], evidence: [], confidence: 0.5 };
    const [p] = await db.transaction(async (tx) => {
      const rows = await tx
        .insert(agentProposals)
        .values({
          tenantId: ctx.tenantId, agentId, tool, title: m.title, summary: m.summary, rationale: m.rationale, evidence: m.evidence,
          payload: input, riskClass: meta.risk, confidence: m.confidence, sourceType: m.sourceType ?? null, sourceId: m.sourceId ?? null,
        })
        .returning();
      await audit(tx, ctx, { actorId: agentId, actorType: "agent", action: "agent.proposal.created", entityType: "proposal", entityId: rows[0].id, payload: { tool, risk: meta.risk } });
      await notifyRoles(tx, ctx.tenantId, ["supervisor"], { title: `Agent proposal: ${m.title}`, href: "/agents" });
      return rows;
    });
    await logCall(ctx, agentId, tool, level, "proposed", false, input);
    return { outcome: "proposed", level, proposalId: p.id };
  }

  const data = await handler(ctx, input, { agentId });
  await logCall(ctx, agentId, tool, level, "executed", false, input);
  return { outcome: "executed", level, data };
}

/** Human decision on a proposal. Execution happens through the same handlers, after re-checking policy. */
export async function decideProposal(ctx: Ctx, proposalId: string, approve: boolean) {
  assertCan(ctx.user.role, "agent.decide");
  const now = new Date();
  const [claimed] = await db
    .update(agentProposals)
    .set({ status: approve ? "approved" : "rejected", decidedBy: ctx.user.id, decidedAt: now })
    .where(and(eq(agentProposals.id, proposalId), eq(agentProposals.tenantId, ctx.tenantId), eq(agentProposals.status, "pending")))
    .returning();
  if (!claimed) throw new ApiError(409, "not-pending", "Proposal is not pending (already decided).");

  const log = (action: string, payload: Record<string, unknown>) =>
    db.transaction((tx) => audit(tx, ctx, { actorId: ctx.user.id, action, entityType: "proposal", entityId: proposalId, payload: { agentId: claimed.agentId, tool: claimed.tool, ...payload } }));

  if (!approve) {
    await log("agent.proposal.rejected", {});
    return { status: "rejected" as const };
  }
  const meta = TOOL_META[claimed.tool];
  const matrix = await getMatrix(ctx.tenantId);
  const fail = async (reason: string) => {
    await db.update(agentProposals).set({ status: "denied", resultRef: reason }).where(eq(agentProposals.id, proposalId));
    await log("agent.proposal.denied", { reason });
    return { status: "denied" as const, reason };
  };
  if (!meta || !HANDLERS[claimed.tool]) return fail("unknown_tool");
  if (await isKilled(ctx.tenantId)) return fail("kill_switch");
  if ((matrix[claimed.agentId]?.[meta.risk] ?? "deny") === "deny") return fail("policy_deny");
  if (!can(ctx.user.role, meta.scope)) return fail("permission_parity");
  try {
    const result = (await HANDLERS[claimed.tool](ctx, claimed.payload, { agentId: claimed.agentId, approvedBy: ctx.user.id })) as { id?: string; number?: string } | null;
    await db.update(agentProposals).set({ status: "executed", resultRef: result?.number ?? result?.id ?? "ok" }).where(eq(agentProposals.id, proposalId));
    await log("agent.proposal.executed", { result: result?.number ?? null });
    return { status: "executed" as const, result };
  } catch (e) {
    return fail(e instanceof Error ? e.message : "error");
  }
}

export async function setKillSwitch(ctx: Ctx, on: boolean) {
  assertCan(ctx.user.role, "agent.kill");
  await db.transaction(async (tx) => {
    await putSetting(tx, ctx.tenantId, "agent.kill", { on }, ctx.user.id);
    await audit(tx, ctx, { actorId: ctx.user.id, action: on ? "agent.kill_switch.engaged" : "agent.kill_switch.released", entityType: "setting", entityId: "agent.kill", payload: { on } });
  });
}

// ---------------- AGT-02 diagnosis: history-based failure-mode ranking ----------------
export async function suggestDiagnosis(ctx: Ctx, classCode: string) {
  const rows = await db
    .select({ mode: workOrders.failureMode })
    .from(workOrders)
    .innerJoin(assets, eq(assets.id, workOrders.assetId))
    .where(and(eq(workOrders.tenantId, ctx.tenantId), eq(assets.classCode, classCode), inArray(workOrders.status, ["completed", "closed"]), sql`${workOrders.failureMode} is not null`));
  const names = await db.select().from(failureCodes).where(and(eq(failureCodes.tenantId, ctx.tenantId), eq(failureCodes.kind, "mode")));
  const counts = new Map<string, number>();
  for (const r of rows) counts.set(r.mode!, (counts.get(r.mode!) ?? 0) + 1);
  return [...counts.entries()]
    .sort((a, b) => b[1] - a[1])
    .slice(0, 3)
    .map(([code, count]) => ({ code, name: names.find((n) => n.code === code)?.name ?? code, count, share: count / rows.length }));
}

const PRIORITY: Record<string, Record<string, number>> = {
  alarm: { A: 1, B: 2, C: 2 },
  warning: { A: 2, B: 3, C: 3 },
};

// ---------------- AGT-01 triage ----------------
export async function runTriage(ctx: Ctx, eventId: string, opts: { service?: boolean } = {}) {
  const [ev] = await db.select().from(conditionEvents).where(and(eq(conditionEvents.id, eventId), eq(conditionEvents.tenantId, ctx.tenantId)));
  if (!ev) throw new ApiError(404, "not-found", "Event not found.");
  const [existing] = await db
    .select({ id: agentProposals.id })
    .from(agentProposals)
    .where(and(eq(agentProposals.tenantId, ctx.tenantId), eq(agentProposals.sourceId, eventId), eq(agentProposals.status, "pending")));
  if (existing) return { outcome: "proposed" as const, proposalId: existing.id, level: "propose" as Level, duplicate: true };

  const [asset] = await db.select().from(assets).where(eq(assets.id, ev.assetId));
  const [sig] = ev.signalId ? await db.select().from(signals).where(eq(signals.id, ev.signalId)) : [];
  const open = await db
    .select({ id: workOrders.id, number: workOrders.number, title: workOrders.title })
    .from(workOrders)
    .where(and(eq(workOrders.assetId, asset.id), inArray(workOrders.status, OPEN_STATUSES), inArray(workOrders.type, ["corrective", "emergency", "condition", "inspection"])));
  const since = new Date(Date.now() - 90 * 86_400_000);
  const [{ n: history }] = await db
    .select({ n: sql<number>`count(*)::int` })
    .from(workOrders)
    .where(and(eq(workOrders.assetId, asset.id), gte(workOrders.createdAt, since), inArray(workOrders.type, ["corrective", "emergency", "condition"])));
  const samples = sig
    ? await db.select({ ts: signalSamples.ts, value: signalSamples.value }).from(signalSamples).where(eq(signalSamples.signalId, sig.id)).orderBy(desc(signalSamples.ts)).limit(6)
    : [];

  // AGT-02 diagnosis is consulted through the gateway so that the read is logged and governed.
  await callTool(ctx, "AGT-02", "workorders.search", { assetId: asset.id, status: "completed" }, { service: opts.service });
  const diag = await suggestDiagnosis(ctx, asset.classCode);

  const evidence: Record<string, unknown>[] = [
    { type: "asset", code: asset.code, criticality: asset.criticality, status: asset.status },
    ...(sig ? [{ type: "signal", tag: sig.tag, unit: sig.unit, latest: samples.map((s) => Math.round(s.value * 100) / 100), threshold: ev.threshold }] : []),
    { type: "history", correctiveLast90d: history },
    ...(diag.length ? [{ type: "diagnosis", rankedModes: diag.map((d) => `${d.name} (${d.count})`) }] : []),
  ];

  if (open.length) {
    const r = await callTool(
      ctx, "AGT-01", "notification.send",
      { role: "planner", title: `Event on ${asset.code} relates to open order ${open[0].number}`, body: ev.message, href: `/work-orders/${open[0].id}` },
      { service: opts.service },
    );
    await db.update(conditionEvents).set({ status: "assessed" }).where(eq(conditionEvents.id, ev.id));
    return { ...r, duplicate: true };
  }

  const instrument = ev.kind === "instrument";
  const priority = instrument ? 4 : (PRIORITY[ev.severity]?.[asset.criticality] ?? 3);
  const rationale = [
    instrument
      ? "Signal pattern points to a sensor or communication fault rather than a machine fault; inspect the instrument first."
      : `${ev.severity.toUpperCase()} persisted across ${sig?.persistence ?? "several"} consecutive samples (threshold ${ev.threshold}).`,
    `Asset criticality ${asset.criticality} with ${ev.severity} severity gives priority ${priority}.`,
    history > 0 ? `${history} corrective order(s) on this asset in the last 90 days.` : "No corrective history on this asset in the last 90 days.",
    ...(diag.length && !instrument ? [`Most frequent historical failure mode for ${asset.classCode}: ${diag[0].name}.`] : []),
    "No open work order exists on this asset, so a new draft is proposed.",
  ];
  const title = instrument ? `Verify instrument: ${sig?.name ?? asset.code} on ${asset.code}` : `Investigate ${ev.severity} on ${asset.code}: ${sig?.name ?? ev.message}`;
  const res = await callTool(
    ctx, "AGT-01", "workorder.create_draft",
    {
      assetId: asset.id, title, description: `${ev.message}.\nValue: ${ev.value}.${diag.length ? `\nSuggested checks: ${diag[0].name}.` : ""}`,
      priority, type: instrument ? "inspection" : "condition", sourceEventId: ev.id, rationale: rationale[0],
    },
    {
      service: opts.service,
      meta: { title, summary: ev.message, rationale, evidence, confidence: instrument ? 0.6 : ev.severity === "alarm" ? 0.85 : 0.7, sourceType: "condition_event", sourceId: ev.id },
    },
  );
  if (res.outcome === "proposed") await db.update(conditionEvents).set({ status: "assessed" }).where(eq(conditionEvents.id, ev.id));
  return res;
}
