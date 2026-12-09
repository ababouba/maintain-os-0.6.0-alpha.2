import { eq, sql } from "drizzle-orm";
import { db } from "@/db";
import {
  assets, failureCodes, inventoryItems, meters, pmPlans, safetyTemplates, settings, signalSamples, signals,
  sites, stock, storerooms, tenants, users, workOrders, workRequests, conditionEvents,
} from "@/db/schema";
import { mulberry32 } from "@/lib/prng";
import { audit, nextNumber, sha256 } from "./kernel";
import { DEFAULT_MATRIX } from "./policy";

const g = globalThis as typeof globalThis & { __maintainReady?: Promise<void> };

export function ensureReady(): Promise<void> {
  if (!g.__maintainReady) {
    g.__maintainReady = init().catch((e) => {
      g.__maintainReady = undefined;
      throw e;
    });
  }
  return g.__maintainReady;
}

async function init() {
  // Audit immutability: reject UPDATE and DELETE at the database level (REQ-PLT-031).
  await db.execute(sql`CREATE OR REPLACE FUNCTION audit_events_immutable() RETURNS trigger AS $f$
    BEGIN RAISE EXCEPTION 'audit_events is append-only'; END; $f$ LANGUAGE plpgsql`);
  await db.execute(sql`DROP TRIGGER IF EXISTS audit_events_no_change ON audit_events`);
  await db.execute(sql`CREATE TRIGGER audit_events_no_change BEFORE UPDATE OR DELETE ON audit_events
    FOR EACH ROW EXECUTE FUNCTION audit_events_immutable()`);

  await db.transaction(async (tx) => {
    await tx.execute(sql`select pg_advisory_xact_lock(7770001)`);
    const existing = await tx.select({ id: tenants.id }).from(tenants).where(eq(tenants.slug, "demo")).limit(1);
    if (existing.length) return;
    await seed(tx);
  });
}

type Tx = Parameters<Parameters<typeof db.transaction>[0]>[0];
const DAY = 86_400_000;
const daysAgo = (n: number) => new Date(Date.now() - n * DAY);

async function seed(tx: Tx) {
  const [tenant] = await tx.insert(tenants).values({ name: "Demo Plant Co.", slug: "demo" }).returning();
  const T = tenant.id;
  const [site] = await tx.insert(sites).values({ tenantId: T, code: "MP", name: "Main plant" }).returning();

  const us = await tx
    .insert(users)
    .values([
      { tenantId: T, name: "Amal Haddad", email: "amal@demo.test", role: "admin", locale: "ar" },
      { tenantId: T, name: "Pedro Alves", email: "pedro@demo.test", role: "planner", locale: "en" },
      { tenantId: T, name: "Li Wei", email: "li.wei@demo.test", role: "supervisor", locale: "zh" },
      { tenantId: T, name: "Omar Nasser", email: "omar@demo.test", role: "technician", locale: "ar" },
      { tenantId: T, name: "Sara Kim", email: "sara@demo.test", role: "technician", locale: "en" },
      { tenantId: T, name: "Nora Quinn", email: "nora@demo.test", role: "requester", locale: "en" },
    ])
    .returning();
  const U = Object.fromEntries(us.map((u) => [u.email.split("@")[0], u]));

  // ----- assets -----
  const [area] = await tx.insert(assets).values({ tenantId: T, siteId: site.id, code: "UTIL-A", name: "Utilities area A", classCode: "AREA", criticality: "B", location: "Building 1" }).returning();
  const mk = (code: string, name: string, classCode: string, criticality: string, extra: Partial<typeof assets.$inferInsert> = {}) => ({
    tenantId: T, siteId: site.id, parentId: area.id, code, name, classCode, criticality, location: "Building 1", ...extra,
  });
  const [p101, c201, cv301, f401] = await tx
    .insert(assets)
    .values([
      mk("P-101", "Cooling water pump", "PUMP", "A", { manufacturer: "Grundfos", serial: "GF-88231" }),
      mk("C-201", "Air compressor", "COMPRESSOR", "A", { manufacturer: "Atlas Copco", serial: "AC-55012" }),
      mk("CV-301", "Packaging conveyor", "CONVEYOR", "B", { manufacturer: "Interroll", serial: "IR-20931" }),
      mk("F-401", "Exhaust fan", "FAN", "C", { manufacturer: "Howden" }),
    ])
    .returning();
  await tx.insert(assets).values({ tenantId: T, siteId: site.id, parentId: p101.id, code: "M-102", name: "Pump motor", classCode: "MOTOR", criticality: "B", location: "Building 1", manufacturer: "ABB" });

  const ms = await tx
    .insert(meters)
    .values([
      { tenantId: T, assetId: p101.id, name: "Run hours", unit: "h", cumulative: 1180, lastRaw: 1180, lastReadAt: new Date() },
      { tenantId: T, assetId: c201.id, name: "Run hours", unit: "h", cumulative: 3920, lastRaw: 3920, lastReadAt: new Date() },
      { tenantId: T, assetId: cv301.id, name: "Cycle counter", unit: "cycles", cumulative: 54000, lastRaw: 54000, rolloverAt: 99999, lastReadAt: new Date() },
    ])
    .returning();

  // ----- failure taxonomy (versioned code sets) -----
  const fc = (kind: string, code: string, name: string, classCode: string | null = null) => ({ tenantId: T, kind, code, name, classCode });
  await tx.insert(failureCodes).values([
    fc("mode", "BEARING_WEAR", "Bearing wear"), fc("mode", "SEAL_LEAK", "Seal leakage", "PUMP"),
    fc("mode", "MISALIGNMENT", "Misalignment"), fc("mode", "OVERHEATING", "Overheating"),
    fc("mode", "ELECTRICAL_FAULT", "Electrical fault"), fc("mode", "BELT_FAILURE", "Belt failure", "CONVEYOR"),
    fc("mode", "FILTER_BLOCKED", "Filter blocked", "COMPRESSOR"),
    fc("cause", "LUBRICATION", "Inadequate lubrication"), fc("cause", "NORMAL_WEAR", "Normal wear"),
    fc("cause", "CONTAMINATION", "Contamination"), fc("cause", "OPERATOR_ERROR", "Operating error"),
    fc("cause", "EXCESS_VIBRATION", "Excess vibration"),
    fc("remedy", "REPLACE", "Replaced component"), fc("remedy", "ADJUST", "Adjusted / aligned"),
    fc("remedy", "LUBRICATE", "Lubricated"), fc("remedy", "CLEAN", "Cleaned"), fc("remedy", "REPAIR", "Repaired"),
  ]);

  // ----- inventory -----
  const [room] = await tx.insert(storerooms).values({ tenantId: T, name: "Main storeroom" }).returning();
  const items = await tx
    .insert(inventoryItems)
    .values([
      { tenantId: T, sku: "BRG-6208", name: "Ball bearing 6208", minQty: 2, unitCost: 24 },
      { tenantId: T, sku: "SEAL-MECH-40", name: "Mechanical seal 40 mm", minQty: 2, unitCost: 85 },
      { tenantId: T, sku: "OIL-ISO68", name: "Hydraulic oil ISO 68 (L)", uom: "L", minQty: 20, unitCost: 4.5 },
      { tenantId: T, sku: "FLT-AIR-201", name: "Compressor air filter", minQty: 1, unitCost: 55 },
      { tenantId: T, sku: "BELT-B88", name: "Conveyor belt B88", minQty: 1, unitCost: 130 },
    ])
    .returning();
  const [brg, seal, oil, flt, belt] = items;
  await tx.insert(inventoryItems).values({ tenantId: T, sku: "BRG-6208-2RS", name: "Sealed bearing 6208-2RS (approved substitute)", minQty: 0, unitCost: 27, substituteOf: brg.id });
  await tx.insert(stock).values([
    { tenantId: T, storeroomId: room.id, itemId: brg.id, onHand: 6 },
    { tenantId: T, storeroomId: room.id, itemId: seal.id, onHand: 1 },
    { tenantId: T, storeroomId: room.id, itemId: oil.id, onHand: 60 },
    { tenantId: T, storeroomId: room.id, itemId: flt.id, onHand: 3 },
    { tenantId: T, storeroomId: room.id, itemId: belt.id, onHand: 1 },
  ]);

  // ----- preventive plans -----
  await tx.insert(pmPlans).values([
    { tenantId: T, assetId: p101.id, name: "Pump lubrication & alignment check", triggerType: "time", intervalDays: 30, lastDoneAt: daysAgo(25), priority: 3, jobPlan: "1. Lubricate bearings\n2. Check coupling alignment\n3. Record vibration", permitRequired: false },
    { tenantId: T, assetId: c201.id, name: "Compressor filter change (500 h)", triggerType: "meter", meterId: ms[1].id, meterInterval: 500, lastMeterValue: 3500, priority: 3, jobPlan: "1. Isolate and depressurize\n2. Replace air filter\n3. Leak test", permitRequired: true },
    { tenantId: T, assetId: cv301.id, name: "Conveyor drive inspection", triggerType: "combined", intervalDays: 14, lastDoneAt: daysAgo(20), meterId: ms[2].id, meterInterval: 20000, lastMeterValue: 40000, priority: 2, jobPlan: "1. Inspect belt tracking\n2. Check drive guard\n3. Torque check", permitRequired: false },
  ]);

  // ----- history + open work -----
  const hist: Array<[typeof p101, string, string, string, string, number]> = [
    [p101, "Bearing noise on pump P-101", "BEARING_WEAR", "LUBRICATION", "REPLACE", 80],
    [p101, "Pump P-101 vibration high", "BEARING_WEAR", "NORMAL_WEAR", "REPLACE", 40],
    [p101, "Seal dripping at P-101", "SEAL_LEAK", "NORMAL_WEAR", "REPLACE", 55],
    [c201, "Compressor trips on temperature", "OVERHEATING", "CONTAMINATION", "CLEAN", 60],
    [cv301, "Conveyor belt snapped", "BELT_FAILURE", "NORMAL_WEAR", "REPLACE", 70],
  ];
  for (const [a, title, mode, cause, remedy, ago] of hist) {
    const number = await nextNumber(tx, T, "wo", "WO");
    await tx.insert(workOrders).values({
      tenantId: T, number, assetId: a.id, title, type: "corrective", priority: 2, status: "closed",
      assignedTo: U.omar.id, createdBy: U.nora.id, failureMode: mode, failureCause: cause, remedy,
      createdAt: daysAgo(ago), startedAt: new Date(daysAgo(ago).getTime() + 3_600_000),
      completedAt: new Date(daysAgo(ago).getTime() + 7 * 3_600_000), closedAt: daysAgo(ago - 1),
      completedBy: U.omar.id, completionNotes: "Completed and tested.", dueAt: daysAgo(ago - 2),
    });
  }
  const n1 = await nextNumber(tx, T, "wo", "WO");
  await tx.insert(workOrders).values({
    tenantId: T, number: n1, assetId: f401.id, title: "Exhaust fan vibrating at startup", type: "corrective", priority: 3,
    status: "in_progress", assignedTo: U.sara.id, createdBy: U.nora.id, startedAt: daysAgo(1), dueAt: new Date(Date.now() + 2 * DAY),
  });
  const n2 = await nextNumber(tx, T, "wo", "WO");
  await tx.insert(workOrders).values({
    tenantId: T, number: n2, assetId: cv301.id, title: "Replace worn idler rollers", type: "corrective", priority: 3,
    status: "planned", createdBy: U.pedro.id, dueAt: new Date(Date.now() - 1 * DAY), permitRequired: true,
  });

  const r1 = await nextNumber(tx, T, "req", "REQ");
  const r2 = await nextNumber(tx, T, "req", "REQ");
  await tx.insert(workRequests).values([
    { tenantId: T, number: r1, assetId: cv301.id, title: "Strange noise at conveyor drive", description: "Rhythmic knocking since the night shift.", priority: 3, requesterId: U.nora.id, slaDueAt: new Date(Date.now() + DAY) },
    { tenantId: T, number: r2, assetId: p101.id, title: "Water dripping near pump seal", description: "Small puddle under the pump.", priority: 2, requesterId: U.nora.id, slaDueAt: new Date(Date.now() + 4 * 3_600_000) },
  ]);

  // ----- signals + deterministic baseline samples -----
  const sg = (asset: typeof p101, tag: string, name: string, unit: string, baseline: number, noise: number, warn: number, alarm: number) => ({
    tenantId: T, assetId: asset.id, tag, name, unit, baseline, noise, warnHigh: warn, alarmHigh: alarm,
  });
  const sigs = await tx
    .insert(signals)
    .values([
      sg(p101, "mp/utilities-a/p-101/vibration", "Bearing vibration", "mm/s", 2.2, 0.15, 4.5, 7.1),
      sg(p101, "mp/utilities-a/p-101/bearing-temp", "Bearing temperature", "°C", 58, 1.2, 80, 95),
      sg(p101, "mp/utilities-a/p-101/motor-current", "Motor current", "A", 42, 0.8, 55, 62),
      sg(c201, "mp/utilities-a/c-201/discharge-pressure", "Discharge pressure", "bar", 7.5, 0.1, 8.8, 9.5),
      sg(c201, "mp/utilities-a/c-201/vibration", "Frame vibration", "mm/s", 3.0, 0.12, 5.5, 8),
      sg(cv301, "mp/utilities-a/cv-301/motor-current", "Drive motor current", "A", 18, 0.5, 26, 30),
    ])
    .returning();
  const now = Math.floor(Date.now() / 60_000) * 60_000;
  const samples: (typeof signalSamples.$inferInsert)[] = [];
  sigs.forEach((s, si) => {
    const rnd = mulberry32(1000 + si);
    for (let i = 40; i >= 1; i--) {
      samples.push({ tenantId: T, signalId: s.id, ts: new Date(now - i * 60_000), value: s.baseline + (rnd() - 0.5) * 2 * s.noise, quality: "good" });
    }
  });
  await tx.insert(signalSamples).values(samples);
  for (const s of sigs) {
    const last = samples.filter((x) => x.signalId === s.id).at(-1)!;
    await tx.update(signals).set({ lastValue: last.value, lastAt: last.ts as Date, lastQuality: "good" }).where(eq(signals.id, s.id));
  }
  void conditionEvents;

  // ----- settings -----
  await tx.insert(settings).values([
    { tenantId: T, key: "sim", value: { scenario: "normal", seed: 42, step: 0 } },
    { tenantId: T, key: "agent.kill", value: { on: false } },
    { tenantId: T, key: "agent.autonomy", value: DEFAULT_MATRIX },
  ]);

  // ----- approved safety templates (hash verified at render; text never LLM-generated, CON-030) -----
  const tpl = {
    en: "STOP: This job requires an issued permit to work and verified isolation before starting. Do not begin until the permit is issued.",
    zh: "停止：本作业开工前必须取得已签发的作业许可并确认隔离。许可未签发前不得开始。",
    ar: "توقف: يتطلب هذا العمل تصريح عمل صادرًا وعزلًا مؤكدًا قبل البدء. لا تبدأ قبل إصدار التصريح.",
  };
  await tx.insert(safetyTemplates).values(
    Object.entries(tpl).map(([locale, text]) => ({
      tenantId: T, code: "permit_required", locale, text, hash: sha256(text), approvedBy: "Safety Committee (v1)",
    })),
  );

  await audit(tx, { tenantId: T }, { actorType: "system", action: "system.seed", entityType: "tenant", entityId: T, payload: { assets: 6, users: us.length } });
}
