import { desc, eq } from "drizzle-orm";
import Link from "next/link";
import { db } from "@/db";
import { assets, users, workRequests } from "@/db/schema";
import { createRequestAction, screenRequestAction } from "@/app/actions";
import { Badge, btn, btnPrimary, Card, Empty, Field, Flash, Hidden, inputCls, PageHeader, prioTone, td as tdCls, th, type Tone } from "@/components/ui";
import { pageCtx } from "@/server/page";

const tone: Record<string, Tone> = { new: "blue", converted: "green", rejected: "red", duplicate: "slate" };

export default async function RequestsPage({ searchParams }: { searchParams: Promise<{ error?: string }> }) {
  const { error } = await searchParams;
  const p = await pageCtx();
  const { ctx, t, td, date } = p;
  const rows = await db
    .select({ r: workRequests, assetCode: assets.code, requester: users.name })
    .from(workRequests)
    .leftJoin(assets, eq(assets.id, workRequests.assetId))
    .leftJoin(users, eq(users.id, workRequests.requesterId))
    .where(eq(workRequests.tenantId, ctx.tenantId))
    .orderBy(desc(workRequests.createdAt));
  const allAssets = await db.select({ id: assets.id, code: assets.code, name: assets.name }).from(assets).where(eq(assets.tenantId, ctx.tenantId)).orderBy(assets.code);

  return (
    <>
      <PageHeader title={t("req.title")} />
      <Flash error={error} />
      <div className="grid gap-4 xl:grid-cols-[1fr_340px]">
        <Card>
          {rows.length === 0 ? <Empty text={t("common.noData")} /> : (
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead><tr><th className={th}>{t("common.number")}</th><th className={th}>{t("common.title")}</th><th className={th}>{t("common.asset")}</th><th className={th}>{t("common.status")}</th><th className={th}>{t("req.slaDue")}</th></tr></thead>
                <tbody className="divide-y divide-line">
                  {rows.map(({ r, assetCode, requester }) => (
                    <tr key={r.id}>
                      <td className={`${tdCls} bidi-iso font-semibold`}>{r.number}</td>
                      <td className={tdCls}>
                        <div>{r.title}</div>
                        <div className="text-xs text-muted">{requester} · <Badge tone={prioTone(r.priority)}>P{r.priority}</Badge></div>
                        {r.feedback && <div className="mt-1 text-xs text-muted">{t("req.feedback")}: {r.feedback}</div>}
                        {r.status === "new" && p.can("request.screen") && (
                          <form action={screenRequestAction} className="mt-2 flex flex-wrap items-center gap-2">
                            <Hidden name="path" value="/requests" /><Hidden name="id" value={r.id} />
                            <input name="feedback" placeholder={t("req.feedback")} aria-label={t("req.feedback")} className={`${inputCls} w-48`} />
                            <input name="duplicateNumber" placeholder="REQ-00001" aria-label={t("req.duplicate")} className={`${inputCls} w-28`} />
                            <button name="action" value="convert" className={btnPrimary}>{t("req.convert")}</button>
                            <button name="action" value="duplicate" className={btn}>{t("req.duplicate")}</button>
                            <button name="action" value="reject" className={btn}>{t("req.reject")}</button>
                          </form>
                        )}
                        {r.workOrderId && <Link href={`/work-orders/${r.workOrderId}`} className="mt-1 inline-block text-xs text-brand">→ {t("nav.workOrders")}</Link>}
                      </td>
                      <td className={`${tdCls} bidi-iso`}>{assetCode ?? "—"}</td>
                      <td className={tdCls}><Badge tone={tone[r.status] ?? "slate"}>{td("rstatus", r.status)}</Badge></td>
                      <td className={`${tdCls} text-xs`}>{date(r.slaDueAt)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>
        <Card title={t("req.new")}>
          <form action={createRequestAction} className="space-y-3">
            <Hidden name="path" value="/requests" />
            <Field label={t("common.asset")}>
              <select name="assetId" className={inputCls} defaultValue="">
                <option value="">{t("common.none")}</option>
                {allAssets.map((a) => <option key={a.id} value={a.id}>{a.code} – {a.name}</option>)}
              </select>
            </Field>
            <Field label={t("common.title")}><input name="title" required minLength={3} className={inputCls} /></Field>
            <Field label={t("common.description")}><textarea name="description" rows={3} className={inputCls} /></Field>
            <Field label={t("common.priority")}>
              <select name="priority" className={inputCls} defaultValue="3">
                {[1, 2, 3, 4].map((n) => <option key={n} value={n}>{td("prio", String(n))}</option>)}
              </select>
            </Field>
            <button className={btnPrimary}>{t("common.submit")}</button>
          </form>
        </Card>
      </div>
    </>
  );
}
