import { and, eq } from "drizzle-orm";
import { db } from "@/db";
import { assets, meterReadings, meters } from "@/db/schema";
import { assertCan } from "./authz";
import { ApiError, type Ctx } from "./core";
import { audit } from "./kernel";

/** Counter delta with rollover handling (REQ-CMN-031). Pure and unit-testable. */
export function meterDelta(prev: number | null, next: number, rolloverAt: number | null) {
  if (prev === null) return { delta: 0, rollover: false };
  if (next >= prev) return { delta: next - prev, rollover: false };
  if (rolloverAt !== null && prev <= rolloverAt) return { delta: rolloverAt - prev + next, rollover: true };
  throw new ApiError(422, "meter-decrease", "Meter reading decreased and no rollover is configured.");
}

export async function addMeterReading(ctx: Ctx, meterId: string, raw: number) {
  assertCan(ctx.user.role, "asset.meter");
  if (!Number.isFinite(raw) || raw < 0) throw new ApiError(422, "validation", "Reading must be a non-negative number.");
  await db.transaction(async (tx) => {
    const [m] = await tx.select().from(meters).where(and(eq(meters.id, meterId), eq(meters.tenantId, ctx.tenantId))).for("update");
    if (!m) throw new ApiError(404, "not-found", "Meter not found.");
    const { delta, rollover } = meterDelta(m.lastRaw, raw, m.rolloverAt);
    const cumulative = m.cumulative + delta;
    await tx.update(meters).set({ lastRaw: raw, cumulative, lastReadAt: new Date() }).where(eq(meters.id, meterId));
    await tx.insert(meterReadings).values({ tenantId: ctx.tenantId, meterId, raw, cumulative, rollover });
    await audit(tx, ctx, { actorId: ctx.user.id, action: "meter.reading", entityType: "meter", entityId: meterId, payload: { raw, cumulative, rollover } });
  });
}

export async function createAsset(
  ctx: Ctx,
  p: { code: string; name: string; classCode: string; criticality: string; parentId?: string | null; location?: string; manufacturer?: string; serial?: string },
) {
  assertCan(ctx.user.role, "asset.write");
  if (!p.code.trim() || !p.name.trim()) throw new ApiError(422, "validation", "Code and name are required.");
  if (!["A", "B", "C"].includes(p.criticality)) throw new ApiError(422, "validation", "Criticality must be A, B or C.");
  return db.transaction(async (tx) => {
    const [dup] = await tx.select({ id: assets.id }).from(assets).where(and(eq(assets.tenantId, ctx.tenantId), eq(assets.code, p.code.trim())));
    if (dup) throw new ApiError(409, "duplicate-asset", `Asset code '${p.code}' already exists.`);
    const [a] = await tx
      .insert(assets)
      .values({
        tenantId: ctx.tenantId, code: p.code.trim(), name: p.name.trim(), classCode: p.classCode.trim().toUpperCase() || "GENERIC",
        criticality: p.criticality, parentId: p.parentId || null, location: p.location || null,
        manufacturer: p.manufacturer || null, serial: p.serial || null,
      })
      .returning();
    await audit(tx, ctx, { actorId: ctx.user.id, action: "asset.created", entityType: "asset", entityId: a.id, payload: { code: a.code } });
    return a;
  });
}
