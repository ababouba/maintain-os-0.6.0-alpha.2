import { desc, eq } from "drizzle-orm";
import { db } from "@/db";
import { jobRuns, safetyTemplates } from "@/db/schema";
import { runJobAction } from "@/app/actions";
import { Badge, btn, Card, Flash, Hidden, PageHeader, td as tdCls, th } from "@/components/ui";
import { ENDPOINTS, PERMISSIONS, ROLE_PERMS, ROLES } from "@/server/authz";
import { JOBS } from "@/server/jobs";
import { sha256 } from "@/server/kernel";
import { pageCtx } from "@/server/page";

export default async function SettingsPage({ searchParams }: { searchParams: Promise<{ error?: string }> }) {
  const { error } = await searchParams;
  const p = await pageCtx();
  const { ctx, t, td, date } = p;
  const [runs, tpls] = await Promise.all([
    db.select().from(jobRuns).where(eq(jobRuns.tenantId, ctx.tenantId)).orderBy(desc(jobRuns.startedAt)).limit(10),
    db.select().from(safetyTemplates).where(eq(safetyTemplates.tenantId, ctx.tenantId)),
  ]);
  return (
    <>
      <PageHeader title={t("set.title")} />
      <Flash error={error} />
      <div className="space-y-4">
        <div className="grid gap-4 lg:grid-cols-2">
          <Card title={t("set.jobs")}>
            {p.can("job.run") ? (
              <div className="flex flex-wrap gap-2">
                {JOBS.map((j) => (
                  <form key={j} action={runJobAction}><Hidden name="path" value="/settings" /><Hidden name="job" value={j} /><button className={btn}>{j}</button></form>
                ))}
              </div>
            ) : <p className="text-sm text-muted">{t("err.forbidden")}</p>}
            <h3 className="mb-1 mt-4 text-xs font-semibold uppercase text-muted">{t("set.jobHistory")}</h3>
            <ul className="divide-y divide-line text-sm">
              {runs.map((r) => (
                <li key={r.id} className="flex items-center justify-between gap-2 py-1.5">
                  <span className="bidi-iso">{r.name}</span>
                  <span className="bidi-iso truncate text-xs text-muted">{JSON.stringify(r.result)}</span>
                  <span className="flex shrink-0 items-center gap-2"><Badge tone={r.status === "succeeded" ? "green" : "red"}>{r.status}</Badge><span className="text-xs text-muted">{date(r.startedAt)}</span></span>
                </li>
              ))}
            </ul>
          </Card>
          <Card title={t("set.safetyTemplates")}>
            <ul className="space-y-3 text-sm">
              {tpls.map((x) => {
                const ok = sha256(x.text) === x.hash;
                return (
                  <li key={x.id}>
                    <div className="mb-1 flex items-center gap-2"><Badge>{x.locale}</Badge><Badge tone={ok ? "green" : "red"}>{ok ? t("set.hashOk") : t("set.hashBad")}</Badge><span className="text-xs text-muted">{t("set.approvedBy")}: {x.approvedBy}</span></div>
                    <p dir={x.locale === "ar" ? "rtl" : "ltr"}>{x.text}</p>
                    <p className="bidi-iso font-mono text-xs text-muted">sha256 {x.hash.slice(0, 16)}…</p>
                  </li>
                );
              })}
            </ul>
          </Card>
        </div>
        <Card title={t("set.permissions")}>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead><tr><th className={th}>Permission</th>{ROLES.map((r) => <th key={r} className={th}>{t(`role.${r}` as never)}</th>)}</tr></thead>
              <tbody className="divide-y divide-line">
                {PERMISSIONS.map((perm) => (
                  <tr key={perm}>
                    <td className={`${tdCls} bidi-iso font-mono text-xs`}>{perm}</td>
                    {ROLES.map((r) => <td key={r} className={tdCls}>{ROLE_PERMS[r].includes(perm) ? "●" : <span className="text-slate-300">○</span>}</td>)}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
        <Card title={t("set.endpoints")}>
          <ul className="grid gap-x-6 gap-y-1 text-xs sm:grid-cols-2">
            {Object.entries(ENDPOINTS).map(([k, v]) => <li key={k} className="bidi-iso flex justify-between font-mono"><span>{k}</span><span className="text-muted">{v}</span></li>)}
          </ul>
        </Card>
      </div>
    </>
  );
}
