import { and, desc, eq, notInArray } from "drizzle-orm";
import Link from "next/link";
import { db } from "@/db";
import { assets, meters, pmPlans, workOrders } from "@/db/schema";
import { createPlanAction, runJobAction } from "@/app/actions";
import { Badge, btnPrimary, btn, Card, Empty, Field, Flash, Hidden, inputCls, PageHeader, td as tdCls, th } from "@/components/ui";
import { pageCtx } from "@/server/page";
import { computeDue } from "@/server/pm";

export default async function PreventivePage({ searchParams }: { searchParams: Promise<{ error?: string }> }) {
  const { error } = await searchParams;
  const p = await pageCtx();
  const { ctx, t, td, date, num } = p;
  const plans = await db.select({ plan: pmPlans, assetCode: assets.code }).from(pmPlans).innerJoin(assets, eq(assets.id, pmPlans.assetId)).where(eq(pmPlans.tenantId, ctx.tenantId)).orderBy(desc(pmPlans.createdAt));
  const ms = await db.select({ m: meters, assetCode: assets.code }).from(meters).innerJoin(assets, eq(assets.id, meters.assetId)).where(eq(meters.tenantId, ctx.tenantId));
  const open = await db.select({ id: workOrders.id, number: workOrders.number, pmPlanId: workOrders.pmPlanId }).from(workOrders).where(and(eq(workOrders.tenantId, ctx.tenantId), notInArray(workOrders.status, ["completed", "closed", "cancelled"])));
  const allAssets = await db.select().from(assets).where(eq(assets.tenantId, ctx.tenantId)).orderBy(assets.code);
  const now = new Date();

  return (
    <>
      <PageHeader
        title={t("pm.title")}
        actions={p.can("pm.manage") && (
          <form action={runJobAction}><Hidden name="path" value="/preventive" /><Hidden name="job" value="pm.generate" /><button className={btnPrimary}>{t("pm.generate")}</button></form>
        )}
      />
      <Flash error={error} />
      <div className="grid gap-4 xl:grid-cols-[1fr_340px]">
        <Card>
          {plans.length === 0 ? <Empty text={t("common.noData")} /> : (
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead><tr><th className={th}>{t("common.name")}</th><th className={th}>{t("common.asset")}</th><th className={th}>{t("pm.trigger")}</th><th className={th}>{t("pm.nextDue")}</th><th className={th}>{t("pm.lastDone")}</th><th className={th}>{t("common.status")}</th></tr></thead>
                <tbody className="divide-y divide-line">
                  {plans.map(({ plan, assetCode }) => {
                    const m = ms.find((x) => x.m.id === plan.meterId);
                    const d = computeDue(plan, m?.m.cumulative ?? null, now);
                    const wo = open.find((o) => o.pmPlanId === plan.id);
                    return (
                      <tr key={plan.id}>
                        <td className={tdCls}>{plan.name}</td>
                        <td className={`${tdCls} bidi-iso`}>{assetCode}</td>
                        <td className={`${tdCls} text-xs`}>
                          {td("pm", plan.triggerType)}
                          {plan.intervalDays ? ` · ${plan.intervalDays} d` : ""}
                          {plan.meterInterval ? ` · ${num(plan.meterInterval, 0)} ${m?.m.unit ?? ""}` : ""}
                        </td>
                        <td className={`${tdCls} text-xs`}>
                          {d.timeDueAt ? date(d.timeDueAt, false) : "—"}
                          {d.meterRemaining !== null && <div className="text-muted">{t("pm.meterRemaining")}: {num(d.meterRemaining, 0)}</div>}
                        </td>
                        <td className={`${tdCls} text-xs`}>{date(plan.lastDoneAt, false)}</td>
                        <td className={tdCls}>
                          {wo ? <Link href={`/work-orders/${wo.id}`}><Badge tone="blue">{t("pm.openOrder")} {wo.number}</Badge></Link> : <Badge tone={d.overdue ? "red" : d.due ? "amber" : "green"}>{d.due ? t("pm.dueNow") : t("pm.upcoming")}</Badge>}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </Card>
        {p.can("pm.manage") && (
          <Card title={t("pm.new")}>
            <form action={createPlanAction} className="space-y-3">
              <Hidden name="path" value="/preventive" />
              <Field label={t("common.asset")}>
                <select name="assetId" required className={inputCls} defaultValue="">
                  <option value="" disabled>—</option>
                  {allAssets.map((a) => <option key={a.id} value={a.id}>{a.code} – {a.name}</option>)}
                </select>
              </Field>
              <Field label={t("common.name")}><input name="name" required className={inputCls} /></Field>
              <Field label={t("pm.trigger")}>
                <select name="triggerType" className={inputCls} defaultValue="time">
                  {["time", "meter", "combined"].map((x) => <option key={x} value={x}>{td("pm", x)}</option>)}
                </select>
              </Field>
              <div className="grid grid-cols-2 gap-3">
                <Field label={t("pm.interval")}><input name="intervalDays" type="number" min="1" className={inputCls} /></Field>
                <Field label={t("pm.meterInterval")}><input name="meterInterval" type="number" min="1" className={inputCls} /></Field>
              </div>
              <Field label={t("assets.meters")}>
                <select name="meterId" className={inputCls} defaultValue="">
                  <option value="">{t("common.none")}</option>
                  {ms.map(({ m, assetCode }) => <option key={m.id} value={m.id}>{assetCode} – {m.name}</option>)}
                </select>
              </Field>
              <Field label={t("pm.jobPlan")}><textarea name="jobPlan" rows={3} className={inputCls} /></Field>
              <label className="flex items-center gap-2 text-sm"><input type="checkbox" name="permitRequired" /> {t("wo.permitRequired")}</label>
              <button className={btn}>{t("common.create")}</button>
            </form>
          </Card>
        )}
      </div>
    </>
  );
}
