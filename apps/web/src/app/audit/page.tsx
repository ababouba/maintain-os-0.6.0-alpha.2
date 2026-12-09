import { desc, eq } from "drizzle-orm";
import Link from "next/link";
import { db } from "@/db";
import { auditEvents } from "@/db/schema";
import { Badge, btnPrimary, Card, PageHeader, td as tdCls, th } from "@/components/ui";
import { verifyChain } from "@/server/kernel";
import { pageCtx } from "@/server/page";

export default async function AuditPage({ searchParams }: { searchParams: Promise<{ verify?: string }> }) {
  const { verify } = await searchParams;
  const p = await pageCtx();
  const { ctx, t, date } = p;
  if (!p.can("audit.read")) return <div role="alert" className="rounded-md bg-red-50 p-4 text-sm text-red-800">{t("err.forbidden")}</div>;
  const rows = await db.select().from(auditEvents).where(eq(auditEvents.tenantId, ctx.tenantId)).orderBy(desc(auditEvents.seq)).limit(100);
  const result = verify ? await verifyChain(ctx.tenantId) : null;
  return (
    <>
      <PageHeader title={t("aud.title")} subtitle={t("aud.immutable")} actions={<Link href="/audit?verify=1" className={btnPrimary}>{t("aud.verify")}</Link>} />
      {result && (
        <div role="status" className={`mb-4 rounded-md border p-3 text-sm ${result.ok ? "border-emerald-300 bg-emerald-50 text-emerald-900" : "border-red-300 bg-red-50 text-red-900"}`}>
          {result.ok ? `✔ ${t("aud.valid")} · ${result.count} ${t("aud.chainLen")}` : `✖ ${t("aud.broken")} ${result.brokenAt}`}
        </div>
      )}
      <Card>
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead><tr><th className={th}>{t("aud.seq")}</th><th className={th}>{t("common.date")}</th><th className={th}>{t("aud.actor")}</th><th className={th}>{t("aud.action")}</th><th className={th}>{t("aud.entity")}</th><th className={th}>{t("aud.hash")}</th></tr></thead>
            <tbody className="divide-y divide-line">
              {rows.map((r) => (
                <tr key={r.id}>
                  <td className={`${tdCls} tabular-nums`}>{r.seq}</td>
                  <td className={`${tdCls} text-xs`}>{date(r.createdAt)}</td>
                  <td className={tdCls}><Badge tone={r.actorType === "agent" ? "purple" : r.actorType === "system" ? "slate" : "blue"}>{r.actorType}</Badge></td>
                  <td className={`${tdCls} bidi-iso text-xs`}>{r.action}</td>
                  <td className={`${tdCls} bidi-iso text-xs`}>{r.entityType}</td>
                  <td className={`${tdCls} bidi-iso font-mono text-xs text-muted`}>{r.hash.slice(0, 12)}…</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </>
  );
}
