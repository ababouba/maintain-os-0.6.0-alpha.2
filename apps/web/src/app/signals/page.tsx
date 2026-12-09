import { desc, eq } from "drizzle-orm";
import { db } from "@/db";
import { assets, conditionEvents, signalSamples, signals } from "@/db/schema";
import { assessEventAction, probeAction, simulateAction, triageAction } from "@/app/actions";
import { Badge, btn, btnPrimary, Card, Empty, Field, Flash, Hidden, inputCls, PageHeader, Sparkline, td as tdCls, th, type Tone } from "@/components/ui";
import { pageCtx } from "@/server/page";
import { getSetting } from "@/server/settings";
import { SCENARIOS } from "@/server/signals";

const evTone: Record<string, Tone> = { new: "red", acknowledged: "amber", assessed: "blue", dismissed: "slate", converted: "green" };

export default async function SignalsPage({ searchParams }: { searchParams: Promise<{ error?: string }> }) {
  const { error } = await searchParams;
  const p = await pageCtx();
  const { ctx, t, td, date, num } = p;
  const sigs = await db.select({ s: signals, assetCode: assets.code }).from(signals).innerJoin(assets, eq(assets.id, signals.assetId)).where(eq(signals.tenantId, ctx.tenantId)).orderBy(signals.tag);
  const series = await Promise.all(sigs.map(async ({ s }) => (await db.select({ v: signalSamples.value }).from(signalSamples).where(eq(signalSamples.signalId, s.id)).orderBy(desc(signalSamples.ts)).limit(40)).map((r) => r.v).reverse()));
  const events = await db.select({ e: conditionEvents, assetCode: assets.code }).from(conditionEvents).innerJoin(assets, eq(assets.id, conditionEvents.assetId)).where(eq(conditionEvents.tenantId, ctx.tenantId)).orderBy(desc(conditionEvents.createdAt)).limit(30);
  const sim = await getSetting<{ scenario: string; step: number }>(ctx.tenantId, "sim", { scenario: "normal", step: 0 });

  return (
    <>
      <PageHeader title={t("sig.title")} subtitle={`${t("sig.readOnly")} · ${t("sig.scenario")}: ${sim.scenario} · step ${sim.step}`} />
      <Flash error={error} />
      <div className="grid gap-4 xl:grid-cols-[1fr_340px]">
        <div className="space-y-4">
          <Card title={t("sig.events")}>
            {events.length === 0 ? <Empty text={t("common.noData")} /> : (
              <ul className="divide-y divide-line">
                {events.map(({ e, assetCode }) => (
                  <li key={e.id} className="flex flex-wrap items-start justify-between gap-3 py-3 text-sm">
                    <div className="min-w-0">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="bidi-iso font-semibold">{assetCode}</span>
                        <Badge tone={e.severity === "alarm" ? "red" : "amber"}>{td("sev", e.severity)}</Badge>
                        <Badge>{td("kind", e.kind)}</Badge>
                        <Badge tone={evTone[e.status]}>{td("evs", e.status)}</Badge>
                      </div>
                      <p className="mt-1">{e.message}</p>
                      <p className="text-xs text-muted">{date(e.createdAt)}</p>
                    </div>
                    {["new", "acknowledged", "assessed"].includes(e.status) && (
                      <div className="flex flex-wrap gap-2">
                        {p.can("event.assess") && e.status === "new" && (
                          <form action={assessEventAction}><Hidden name="path" value="/signals" /><Hidden name="id" value={e.id} /><button name="action" value="acknowledge" className={btn}>{t("sig.ack")}</button></form>
                        )}
                        {p.can("event.assess") && (
                          <form action={assessEventAction}><Hidden name="path" value="/signals" /><Hidden name="id" value={e.id} /><button name="action" value="dismiss" className={btn}>{t("sig.dismiss")}</button></form>
                        )}
                        {p.can("agent.read") && p.can("wo.create") && (
                          <form action={triageAction}><Hidden name="path" value="/signals" /><Hidden name="id" value={e.id} /><button className={btnPrimary}>{t("sig.runTriage")}</button></form>
                        )}
                      </div>
                    )}
                  </li>
                ))}
              </ul>
            )}
          </Card>
          <Card title={t("sig.catalog")}>
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead><tr><th className={th}>{t("sig.tag")}</th><th className={th}>{t("sig.last")}</th><th className={th}>{t("sig.warn")} / {t("sig.alarm")}</th><th className={th}>{t("sig.trend")}</th></tr></thead>
                <tbody className="divide-y divide-line">
                  {sigs.map(({ s, assetCode }, i) => (
                    <tr key={s.id}>
                      <td className={tdCls}><div className="font-medium">{s.name}</div><div className="bidi-iso text-xs text-muted">{assetCode} · {s.tag}</div></td>
                      <td className={`${tdCls} tabular-nums`}><span className="bidi-iso">{num(s.lastValue, 2)} {s.unit}</span><div className="text-xs text-muted">{s.lastQuality} · {date(s.lastAt)}</div></td>
                      <td className={`${tdCls} text-xs tabular-nums`}><span className="bidi-iso">{s.warnHigh ?? "—"} / {s.alarmHigh ?? "—"} · n={s.persistence}</span></td>
                      <td className={tdCls}><Sparkline values={series[i]} warn={s.warnHigh} alarm={s.alarmHigh} /></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        </div>
        <div className="space-y-4">
          {p.can("job.run") && (
            <Card title={t("sig.simulate")}>
              <form action={simulateAction} className="space-y-3">
                <Hidden name="path" value="/signals" />
                <Field label={t("sig.scenario")}>
                  <select name="scenario" defaultValue={sim.scenario} className={inputCls}>
                    {SCENARIOS.map((x) => <option key={x} value={x}>{x}</option>)}
                  </select>
                </Field>
                <Field label={t("common.qty")}><input name="count" type="number" min="1" max="40" defaultValue={10} className={inputCls} /></Field>
                <button className={btnPrimary}>{t("common.run")}</button>
              </form>
            </Card>
          )}
          <Card title={t("sig.probe")}>
            <p className="mb-3 text-xs text-muted">{t("sig.probeHelp")}</p>
            <form action={probeAction} className="space-y-2">
              <Hidden name="path" value="/signals" />
              <input name="tag" defaultValue="mp/utilities-a/p-101/setpoint" aria-label={t("sig.tag")} className={`${inputCls} bidi-iso`} />
              <input name="value" defaultValue="0" aria-label={t("common.value")} className={inputCls} />
              <button className={btn}>{t("common.run")}</button>
            </form>
          </Card>
        </div>
      </div>
    </>
  );
}
