import { desc, eq, inArray, and, sql } from "drizzle-orm";
import Link from "next/link";
import { db } from "@/db";
import { agentProposals, assets, conditionEvents, workOrders } from "@/db/schema";
import { Badge, Card, Empty, PageHeader, prioTone, woTone } from "@/components/ui";
import { computeKpis } from "@/server/kpi";
import { pageCtx } from "@/server/page";
import type { Key } from "@/i18n";

export default async function Dashboard() {
  const p = await pageCtx();
  const { ctx, t, td, date } = p;
  const k = await computeKpis(ctx.tenantId);
  const labels: Record<string, Key> = { backlog: "kpi.backlog", overdue: "kpi.overdue", pm_compliance: "kpi.pmCompliance", mttr: "kpi.mttr", reactive: "kpi.reactive", dq: "kpi.dqCodes" };
  const pairName: Record<string, Key> = { backlog: "kpi.overdue", overdue: "kpi.backlog", pm_compliance: "kpi.reactive", mttr: "kpi.dqCodes", reactive: "kpi.pmCompliance", dq: "kpi.mttr" };

  const recent = await db
    .select({ id: workOrders.id, number: workOrders.number, title: workOrders.title, status: workOrders.status, priority: workOrders.priority, assetCode: assets.code })
    .from(workOrders)
    .innerJoin(assets, eq(assets.id, workOrders.assetId))
    .where(eq(workOrders.tenantId, ctx.tenantId))
    .orderBy(desc(workOrders.createdAt))
    .limit(6);
  const events = await db
    .select({ id: conditionEvents.id, severity: conditionEvents.severity, message: conditionEvents.message, createdAt: conditionEvents.createdAt, assetCode: assets.code })
    .from(conditionEvents)
    .innerJoin(assets, eq(assets.id, conditionEvents.assetId))
    .where(and(eq(conditionEvents.tenantId, ctx.tenantId), inArray(conditionEvents.status, ["new", "acknowledged", "assessed"])))
    .orderBy(desc(conditionEvents.createdAt))
    .limit(5);
  const [{ n: pending }] = await db
    .select({ n: sql<number>`count(*)::int` })
    .from(agentProposals)
    .where(and(eq(agentProposals.tenantId, ctx.tenantId), eq(agentProposals.status, "pending")));

  const tiles = [k.backlog, k.overdue, k.pmCompliance, k.mttr, k.reactive, k.dq];
  return (
    <>
      <PageHeader title={t("dash.title")} subtitle={t("dash.subtitle")} />
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
        {tiles.map((x) => (
          <div key={x.id} className="rounded-lg border border-line bg-panel p-4 shadow-sm">
            <div className="text-xs font-medium text-muted">{t(labels[x.id])}</div>
            <div className="mt-1 text-3xl font-semibold tabular-nums">{x.display}</div>
            <p className="mt-2 text-xs text-muted">
              {t("kpi.def")} {x.version}: {x.definition}
            </p>
            <p className="mt-1 text-xs text-muted">
              {t("kpi.guardrail")}: {t(pairName[x.id])}
            </p>
          </div>
        ))}
      </div>

      <div className="mt-6 grid gap-4 lg:grid-cols-2">
        <Card title={t("dash.recentOrders")} actions={<Link href="/work-orders" className="text-xs text-brand">{t("common.open")}</Link>}>
          {recent.length === 0 ? <Empty text={t("common.noData")} /> : (
            <ul className="divide-y divide-line">
              {recent.map((w) => (
                <li key={w.id} className="flex items-center justify-between gap-3 py-2 text-sm">
                  <Link href={`/work-orders/${w.id}`} className="min-w-0 truncate hover:underline">
                    <span className="bidi-iso font-semibold">{w.number}</span> {w.title} <span className="bidi-iso text-muted">· {w.assetCode}</span>
                  </Link>
                  <span className="flex shrink-0 gap-1.5">
                    <Badge tone={prioTone(w.priority)}>P{w.priority}</Badge>
                    <Badge tone={woTone(w.status)}>{td("wos", w.status)}</Badge>
                  </span>
                </li>
              ))}
            </ul>
          )}
        </Card>
        <div className="space-y-4">
          <Card title={t("dash.openEvents")} actions={<Link href="/signals" className="text-xs text-brand">{t("common.open")}</Link>}>
            {events.length === 0 ? <Empty text={t("common.noData")} /> : (
              <ul className="divide-y divide-line">
                {events.map((e) => (
                  <li key={e.id} className="flex items-start justify-between gap-3 py-2 text-sm">
                    <span><span className="bidi-iso font-semibold">{e.assetCode}</span> – {e.message}</span>
                    <span className="shrink-0 text-end">
                      <Badge tone={e.severity === "alarm" ? "red" : "amber"}>{td("sev", e.severity)}</Badge>
                      <div className="mt-1 text-xs text-muted">{date(e.createdAt)}</div>
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </Card>
          <Card title={t("dash.pendingProposals")} actions={<Link href="/agents" className="text-xs text-brand">{t("common.open")}</Link>}>
            <div className="text-3xl font-semibold tabular-nums">{pending}</div>
          </Card>
        </div>
      </div>
    </>
  );
}
