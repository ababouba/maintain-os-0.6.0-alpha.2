import { and, desc, eq } from "drizzle-orm";
import Link from "next/link";
import { db } from "@/db";
import { assets, users, workOrders } from "@/db/schema";
import { Badge, btn, btnPrimary, Card, Empty, PageHeader, prioTone, td as tdCls, th, woTone } from "@/components/ui";
import { pageCtx } from "@/server/page";
import { WO_STATUSES } from "@/server/workflow";

export default async function WorkOrdersPage({ searchParams }: { searchParams: Promise<{ status?: string }> }) {
  const { status } = await searchParams;
  const p = await pageCtx();
  const { ctx, t, td, date } = p;
  const filter = status && (WO_STATUSES as readonly string[]).includes(status) ? status : undefined;
  const rows = await db
    .select({ w: workOrders, assetCode: assets.code, assignee: users.name })
    .from(workOrders)
    .innerJoin(assets, eq(assets.id, workOrders.assetId))
    .leftJoin(users, eq(users.id, workOrders.assignedTo))
    .where(and(eq(workOrders.tenantId, ctx.tenantId), filter ? eq(workOrders.status, filter) : undefined))
    .orderBy(desc(workOrders.createdAt))
    .limit(200);

  return (
    <>
      <PageHeader title={t("wo.title")} actions={p.can("wo.create") && <Link href="/work-orders/new" className={btnPrimary}>{t("wo.new")}</Link>} />
      <div className="mb-4 flex flex-wrap gap-2" role="group" aria-label={t("common.status")}>
        <Link href="/work-orders" className={`${btn} ${!filter ? "!border-brand !text-brand" : ""}`}>{t("common.all")}</Link>
        {WO_STATUSES.map((s) => (
          <Link key={s} href={`/work-orders?status=${s}`} className={`${btn} ${filter === s ? "!border-brand !text-brand" : ""}`}>{td("wos", s)}</Link>
        ))}
      </div>
      <Card>
        {rows.length === 0 ? <Empty text={t("common.noData")} /> : (
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead><tr><th className={th}>{t("common.number")}</th><th className={th}>{t("common.title")}</th><th className={th}>{t("common.asset")}</th><th className={th}>{t("common.type")}</th><th className={th}>{t("common.priority")}</th><th className={th}>{t("common.status")}</th><th className={th}>{t("common.assignee")}</th><th className={th}>{t("common.due")}</th></tr></thead>
              <tbody className="divide-y divide-line">
                {rows.map(({ w, assetCode, assignee }) => (
                  <tr key={w.id} className="hover:bg-slate-50">
                    <td className={`${tdCls} bidi-iso font-semibold`}><Link href={`/work-orders/${w.id}`} className="text-brand hover:underline">{w.number}</Link></td>
                    <td className={tdCls}>{w.title}</td>
                    <td className={`${tdCls} bidi-iso`}>{assetCode}</td>
                    <td className={tdCls}>{td("wot", w.type)}</td>
                    <td className={tdCls}><Badge tone={prioTone(w.priority)}>{td("prio", String(w.priority))}</Badge></td>
                    <td className={tdCls}><Badge tone={woTone(w.status)}>{td("wos", w.status)}</Badge></td>
                    <td className={tdCls}>{assignee ?? "—"}</td>
                    <td className={`${tdCls} text-xs ${w.dueAt && w.dueAt < new Date() && !["completed", "closed", "cancelled"].includes(w.status) ? "font-semibold text-red-700" : ""}`}>{date(w.dueAt)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </>
  );
}
