import { and, asc, desc, eq, inArray } from "drizzle-orm";
import { db } from "@/db";
import { assets, conditionEvents, signalSamples, signals } from "@/db/schema";
import { mulberry32 } from "@/lib/prng";
import { runTriage } from "./agents";
import { assertCan } from "./authz";
import { ApiError, type Ctx, type Tx } from "./core";
import { audit, emit } from "./kernel";
import { notifyRoles } from "./notify";
import { getSetting, putSetting } from "./settings";

type Sig = typeof signals.$inferSelect;
const OPEN_EVENT = ["new", "acknowledged", "assessed"];

async function evaluate(tx: Tx, ctx: Ctx, sig: Sig): Promise<string[]> {
  const created: string[] = [];
  const recent = await tx
    .select({ value: signalSamples.value })
    .from(signalSamples)
    .where(and(eq(signalSamples.signalId, sig.id), eq(signalSamples.quality, "good")))
    .orderBy(desc(signalSamples.ts))
    .limit(Math.max(sig.persistence, 6));
  const [asset] = await tx.select().from(assets).where(eq(assets.id, sig.assetId));

  const open = async (severity: string, kind: string) => {
    const rows = await tx
      .select({ id: conditionEvents.id })
      .from(conditionEvents)
      .where(and(eq(conditionEvents.signalId, sig.id), eq(conditionEvents.severity, severity), eq(conditionEvents.kind, kind), inArray(conditionEvents.status, OPEN_EVENT)));
    return rows.length > 0;
  };
  const raise = async (severity: "warning" | "alarm", kind: "threshold" | "instrument", message: string, value: number, threshold: number | null) => {
    if (await open(severity, kind)) return;
    const [ev] = await tx.insert(conditionEvents).values({ tenantId: ctx.tenantId, assetId: sig.assetId, signalId: sig.id, kind, severity, message, value, threshold }).returning();
    await audit(tx, ctx, { actorType: "system", actorId: "ingestion", action: "condition_event.raised", entityType: "condition_event", entityId: ev.id, payload: { tag: sig.tag, severity, kind, value } });
    await emit(tx, ctx.tenantId, "cmms.condition_event.raised", { id: ev.id, severity });
    await notifyRoles(tx, ctx.tenantId, ["supervisor", "planner"], {
      title: `${severity === "alarm" ? "ALARM" : "Warning"}: ${asset.code} – ${sig.name}`, body: message, href: "/signals", ackRequired: severity === "alarm",
    });
    created.push(ev.id);
  };

  const lastN = recent.slice(0, sig.persistence);
  if (lastN.length === sig.persistence) {
    if (sig.alarmHigh !== null && lastN.every((r) => r.value >= sig.alarmHigh!)) {
      await raise("alarm", "threshold", `${sig.name} ≥ ${sig.alarmHigh} ${sig.unit} for ${sig.persistence} consecutive samples`, lastN[0].value, sig.alarmHigh);
    } else if (sig.warnHigh !== null && lastN.every((r) => r.value >= sig.warnHigh!)) {
      await raise("warning", "threshold", `${sig.name} ≥ ${sig.warnHigh} ${sig.unit} for ${sig.persistence} consecutive samples`, lastN[0].value, sig.warnHigh);
    }
  }
  // Sensor-versus-machine disambiguation: a perfectly flat noisy signal indicates an instrument problem.
  if (recent.length >= 6 && sig.noise > 0 && recent.every((r) => r.value === recent[0].value)) {
    await raise("warning", "instrument", `${sig.name} is flat-lined (identical values): suspect sensor or comms fault, not the machine`, recent[0].value, null);
  }
  return created;
}

export type IngestResult = { status: "stored" | "duplicate" | "late" | "stored_bad"; events: string[] };

export async function ingestSample(
  ctx: Ctx,
  p: { signalId: string; ts: Date; value: number; quality?: string },
  opts: { skipTriage?: boolean } = {},
): Promise<IngestResult> {
  assertCan(ctx.user.role, "signal.ingest");
  const quality = p.quality ?? "good";
  if (!["good", "uncertain", "bad"].includes(quality)) throw new ApiError(422, "validation", "Quality must be good, uncertain or bad.");
  if (!Number.isFinite(p.value)) throw new ApiError(422, "validation", "Value must be a finite number.");
  if (Number.isNaN(p.ts.getTime())) throw new ApiError(422, "validation", "Invalid timestamp.");

  const result = await db.transaction(async (tx): Promise<IngestResult> => {
    const [sig] = await tx.select().from(signals).where(and(eq(signals.id, p.signalId), eq(signals.tenantId, ctx.tenantId))).for("update");
    if (!sig) throw new ApiError(404, "not-found", "Signal not found.");
    const ins = await tx
      .insert(signalSamples)
      .values({ tenantId: ctx.tenantId, signalId: sig.id, ts: p.ts, value: p.value, quality })
      .onConflictDoNothing()
      .returning({ id: signalSamples.id });
    if (!ins.length) return { status: "duplicate", events: [] };
    if (quality === "bad") return { status: "stored_bad", events: [] };
    if (sig.lastAt && p.ts < sig.lastAt) return { status: "late", events: [] }; // stored for history, no live update
    await tx.update(signals).set({ lastValue: p.value, lastAt: p.ts, lastQuality: quality }).where(eq(signals.id, sig.id));
    const events = await evaluate(tx, ctx, { ...sig, lastValue: p.value });
    return { status: "stored", events };
  });

  if (!opts.skipTriage) {
    for (const id of result.events) {
      try {
        await runTriage(ctx, id, { service: true });
      } catch (e) {
        console.error("[triage]", e);
      }
    }
  }
  return result;
}

export async function assessEvent(ctx: Ctx, id: string, action: "acknowledge" | "dismiss") {
  assertCan(ctx.user.role, "event.assess");
  await db.transaction(async (tx) => {
    const [ev] = await tx.select().from(conditionEvents).where(and(eq(conditionEvents.id, id), eq(conditionEvents.tenantId, ctx.tenantId))).for("update");
    if (!ev) throw new ApiError(404, "not-found", "Event not found.");
    if (ev.status === "converted") throw new ApiError(409, "already-converted", "Event is already converted to a work order.");
    const status = action === "acknowledge" ? "acknowledged" : "dismissed";
    await tx.update(conditionEvents).set({ status }).where(eq(conditionEvents.id, id));
    await audit(tx, ctx, { actorId: ctx.user.id, action: `condition_event.${action}`, entityType: "condition_event", entityId: id, payload: { status } });
  });
}

export const SCENARIOS = ["normal", "bearing_degradation", "sensor_flatline", "pressure_spike"] as const;
type Sim = { scenario: string; seed: number; step: number; startStep: number };

export async function setScenario(ctx: Ctx, scenario: string) {
  assertCan(ctx.user.role, "job.run");
  if (!(SCENARIOS as readonly string[]).includes(scenario)) throw new ApiError(422, "validation", "Unknown scenario.");
  const sim = await getSetting<Sim>(ctx.tenantId, "sim", { scenario: "normal", seed: 42, step: 0, startStep: 0 });
  await db.transaction(async (tx) => {
    await putSetting(tx, ctx.tenantId, "sim", { ...sim, scenario, startStep: sim.step }, ctx.user.id);
    await audit(tx, ctx, { actorId: ctx.user.id, action: "simulator.scenario", entityType: "simulator", entityId: "sim", payload: { scenario } });
  });
}

/** Deterministic plant simulator: same seed + scenario + step → same values (REQ-CMN-120). */
export async function tickSimulator(ctx: Ctx, count: number) {
  assertCan(ctx.user.role, "job.run");
  const n = Math.min(Math.max(Math.floor(count) || 1, 1), 40);
  let sim = await getSetting<Sim>(ctx.tenantId, "sim", { scenario: "normal", seed: 42, step: 0, startStep: 0 });
  let samples = 0;
  const eventIds: string[] = [];
  for (let i = 0; i < n; i++) {
    const step = sim.step + 1;
    const sigs = await db.select().from(signals).where(eq(signals.tenantId, ctx.tenantId)).orderBy(asc(signals.tag));
    for (let si = 0; si < sigs.length; si++) {
      const s = sigs[si];
      const rnd = mulberry32(sim.seed * 7919 + step * 131 + si);
      let value = s.baseline + (rnd() - 0.5) * 2 * s.noise;
      const k = Math.max(0, step - sim.startStep);
      if (sim.scenario === "bearing_degradation" && s.tag.includes("/p-101/")) {
        if (s.tag.endsWith("vibration")) value += 0.35 * k;
        if (s.tag.endsWith("bearing-temp")) value += 0.9 * k;
        if (s.tag.endsWith("motor-current")) value += 0.25 * k;
      }
      if (sim.scenario === "pressure_spike" && s.tag.endsWith("c-201/discharge-pressure")) value += 0.12 * k;
      if (sim.scenario === "sensor_flatline" && s.tag.endsWith("c-201/vibration")) value = s.baseline;
      const ts = new Date((s.lastAt?.getTime() ?? Date.now()) + 60_000);
      const r = await ingestSample(ctx, { signalId: s.id, ts, value: Math.round(value * 1000) / 1000 }, { skipTriage: true });
      if (r.status === "stored") samples++;
      eventIds.push(...r.events);
    }
    sim = { ...sim, step };
  }
  await putSetting(db, ctx.tenantId, "sim", sim, ctx.user.id);
  for (const id of eventIds) {
    try {
      await runTriage(ctx, id, { service: true });
    } catch (e) {
      console.error("[triage]", e);
    }
  }
  return { samples, events: eventIds.length, step: sim.step, scenario: sim.scenario };
}
