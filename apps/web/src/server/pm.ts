import { and, eq } from "drizzle-orm";
import { db } from "@/db";
import { meters, pmPlans } from "@/db/schema";
import { assertCan } from "./authz";
import { ApiError, type Ctx } from "./core";
import { audit } from "./kernel";
import { createWorkOrderTx } from "./workorders";

const DAY = 86_400_000;

export type PlanLike = {
  triggerType: string;
  intervalDays: number | null;
  meterInterval: number | null;
  lastDoneAt: Date | null;
  lastMeterValue: number;
  toleranceDays: number;
  callHorizonDays: number;
  createdAt: Date;
};

/** Next-due logic for time, meter and combined triggers. Pure (REQ-PMP-005). */
export function computeDue(plan: PlanLike, meterCum: number | null, now: Date) {
  const usesTime = plan.triggerType !== "meter" && plan.intervalDays;
  const usesMeter = plan.triggerType !== "time" && plan.meterInterval && meterCum !== null;
  const timeDueAt = usesTime ? new Date((plan.lastDoneAt ?? plan.createdAt).getTime() + plan.intervalDays! * DAY) : null;
  const meterRemaining = usesMeter ? plan.lastMeterValue + plan.meterInterval! - meterCum! : null;
  const timeDue = !!timeDueAt && now.getTime() >= timeDueAt.getTime() - plan.callHorizonDays * DAY;
  const meterDue = meterRemaining !== null && meterRemaining <= 0.1 * plan.meterInterval!;
  const overdue =
    (!!timeDueAt && now.getTime() > timeDueAt.getTime() + plan.toleranceDays * DAY) || (meterRemaining !== null && meterRemaining < 0);
  return { timeDueAt, meterRemaining, due: timeDue || meterDue, overdue };
}

export async function generatePm(ctx: Ctx) {
  assertCan(ctx.user.role, "pm.manage");
  const plans = await db.select().from(pmPlans).where(and(eq(pmPlans.tenantId, ctx.tenantId), eq(pmPlans.active, true)));
  const now = new Date();
  let created = 0;
  let skipped = 0;
  for (const plan of plans) {
    let cum: number | null = null;
    if (plan.meterId) {
      const [m] = await db.select().from(meters).where(eq(meters.id, plan.meterId));
      cum = m?.cumulative ?? null;
    }
    const d = computeDue(plan, cum, now);
    if (!d.due) continue;
    try {
      await db.transaction(async (tx) => {
        await createWorkOrderTx(tx, ctx, {
          assetId: plan.assetId, title: `PM: ${plan.name}`, description: plan.jobPlan, type: "preventive", priority: plan.priority,
          status: "planned", pmPlanId: plan.id, permitRequired: plan.permitRequired, createdBy: null,
          dueAt: d.timeDueAt ?? new Date(now.getTime() + 7 * DAY), actor: { type: "system", id: "pm-generator" },
        });
      });
      created++;
    } catch (e) {
      // unique index wo_open_pm_uq prevents duplicates (REQ-PMP-009)
      if ((e as { cause?: { code?: string } }).cause?.code === "23505" || (e as { code?: string }).code === "23505") skipped++;
      else throw e;
    }
  }
  return { created, skipped, evaluated: plans.length };
}

export async function createPlan(
  ctx: Ctx,
  p: { assetId: string; name: string; triggerType: string; intervalDays?: number; meterId?: string; meterInterval?: number; jobPlan?: string; priority?: number; permitRequired?: boolean },
) {
  assertCan(ctx.user.role, "pm.manage");
  if (!p.name.trim()) throw new ApiError(422, "validation", "Name is required.");
  if (!["time", "meter", "combined"].includes(p.triggerType)) throw new ApiError(422, "validation", "Invalid trigger.");
  if (p.triggerType !== "meter" && !(p.intervalDays && p.intervalDays > 0)) throw new ApiError(422, "validation", "A positive interval in days is required.");
  if (p.triggerType !== "time" && !(p.meterId && p.meterInterval && p.meterInterval > 0)) throw new ApiError(422, "validation", "A meter and positive meter interval are required.");
  await db.transaction(async (tx) => {
    let lastMeter = 0;
    if (p.meterId) {
      const [m] = await tx.select().from(meters).where(eq(meters.id, p.meterId));
      lastMeter = m?.cumulative ?? 0;
    }
    const [plan] = await tx
      .insert(pmPlans)
      .values({
        tenantId: ctx.tenantId, assetId: p.assetId, name: p.name.trim(), triggerType: p.triggerType,
        intervalDays: p.intervalDays ?? null, meterId: p.meterId || null, meterInterval: p.meterInterval ?? null,
        lastMeterValue: lastMeter, jobPlan: p.jobPlan || null, priority: p.priority ?? 3, permitRequired: !!p.permitRequired,
      })
      .returning();
    await audit(tx, ctx, { actorId: ctx.user.id, action: "pm_plan.created", entityType: "pm_plan", entityId: plan.id, payload: { name: plan.name } });
  });
}
