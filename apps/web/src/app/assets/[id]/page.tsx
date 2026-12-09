import { and, desc, eq } from "drizzle-orm";
import Link from "next/link";
import { notFound } from "next/navigation";
import { db } from "@/db";
import { assets, conditionEvents, meters, signalSamples, signals, workOrders } from "@/db/schema";
import { meterReadingAction } from "@/app/actions";
import { Badge, btn, Card, Empty, Flash, Hidden, inputCls, PageHeader, Sparkline, woTone } from "@/components/ui";
import { pageCtx } from "@/server/page";

export default async function AssetPage({ params, searchParams }: { params: Promise<{ id: string }>; searchParams: Promise<{ error?: string }> }) {
  const { id } = await params;
  const { error } = await searchParams;
  const p = await pageCtx();
  const { ctx, t, td, date, num } = p;
  if (!/^[0-9a-f-]{36}$/i.test(id)) notFound();
  const [asset] = await db.select().from(assets).where(and(eq(assets.id, id), eq(assets.tenantId, ctx.tenantId)));
  if (!asset) notFound();

  const [children, ms, sigs, orders, events] = await Promise.all([
    db.select().from(assets).where(eq(assets.parentId, id)),
    db.select().from(meters).where(eq(meters.assetId, id)),
    db.select().from(signals).where(eq(signals.assetId, id)),
    db.select().from(workOrders).where(eq(workOrders.assetId, id)).orderBy(desc(workOrders.createdAt)).limit(15),
    db.select().from(conditionEvents).where(eq(conditionEvents.assetId, id)).orderBy(desc(conditionEvents.createdAt)).limit(10),
  ]);
  const series = await Promise.all(
    sigs.map(async (s) => {
      const rows = await db.select({ v: signalSamples.value }).from(signalSamples).where(eq(signalSamples.signalId, s.id)).orderBy(desc(signalSamples.ts)).limit(40);
      return rows.map((r) => r.v).reverse();
    }),
  );
  const timeline = [
    ...orders.map((o) => ({ at: o.createdAt, text: `${o.number} · ${o.title}`, kind: td("wos", o.status), href: `/work-orders/${o.id}` })),
    ...events.map((e) => ({ at: e.createdAt, text: e.message, kind: td("sev", e.severity), href: "/signals" })),
  ].sort((a, b) => b.at.getTime() - a.at.getTime());

  return (
    <>
      <PageHeader
        title={`${asset.code} – ${asset.name}`}
        subtitle={`${asset.classCode} · ${td("crit", asset.criticality)} · ${td("asset", asset.status)}`}
        actions={<Link className={btn} href="/assets">{t("common.back")}</Link>}
      />
      <Flash error={error} />
      <div className="grid gap-4 lg:grid-cols-2">
        <Card title={t("common.details")}>
          <dl className="grid grid-cols-2 gap-x-4 gap-y-2 text-sm">
            <dt className="text-muted">{t("common.location")}</dt><dd>{asset.location ?? "—"}</dd>
            <dt className="text-muted">{t("assets.manufacturer")}</dt><dd>{asset.manufacturer ?? "—"}</dd>
            <dt className="text-muted">{t("assets.serial")}</dt><dd className="bidi-iso">{asset.serial ?? "—"}</dd>
            <dt className="text-muted">{t("common.created")}</dt><dd>{date(asset.createdAt, false)}</dd>
          </dl>
          {children.length > 0 && (
            <div className="mt-4">
              <h3 className="mb-1 text-xs font-semibold uppercase text-muted">{t("assets.children")}</h3>
              <ul className="text-sm">{children.map((c) => <li key={c.id}><Link className="text-brand hover:underline" href={`/assets/${c.id}`}><span className="bidi-iso">{c.code}</span> – {c.name}</Link></li>)}</ul>
            </div>
          )}
        </Card>

        <Card title={t("assets.meters")}>
          {ms.length === 0 ? <Empty text={t("common.noData")} /> : ms.map((m) => (
            <div key={m.id} className="flex flex-wrap items-center justify-between gap-2 border-b border-line py-2 last:border-0">
              <div>
                <div className="text-sm font-medium">{m.name}</div>
                <div className="text-xs text-muted">{num(m.cumulative, 0)} {m.unit}{m.rolloverAt ? ` · ${t("assets.rollover")} ${num(m.rolloverAt, 0)}` : ""}</div>
              </div>
              {p.can("asset.meter") && (
                <form action={meterReadingAction} className="flex items-center gap-2">
                  <Hidden name="path" value={`/assets/${id}`} /><Hidden name="meterId" value={m.id} />
                  <input name="value" type="number" step="any" min="0" required placeholder={m.unit} aria-label={`${m.name} ${t("assets.addReading")}`} className={`${inputCls} w-28`} />
                  <button className={btn}>{t("assets.addReading")}</button>
                </form>
              )}
            </div>
          ))}
        </Card>

        <Card title={t("assets.signals")} className="lg:col-span-2">
          {sigs.length === 0 ? <Empty text={t("common.noData")} /> : (
            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
              {sigs.map((s, i) => (
                <div key={s.id} className="rounded-md border border-line p-3">
                  <div className="text-xs text-muted">{s.name}</div>
                  <div className="mb-1 text-xl font-semibold tabular-nums"><span className="bidi-iso">{num(s.lastValue, 2)} {s.unit}</span></div>
                  <Sparkline values={series[i]} warn={s.warnHigh} alarm={s.alarmHigh} />
                </div>
              ))}
            </div>
          )}
        </Card>

        <Card title={t("assets.timeline")} className="lg:col-span-2">
          {timeline.length === 0 ? <Empty text={t("common.noData")} /> : (
            <ul className="divide-y divide-line">
              {timeline.map((x, i) => (
                <li key={i} className="flex items-center justify-between gap-3 py-2 text-sm">
                  <Link href={x.href} className="min-w-0 truncate hover:underline">{x.text}</Link>
                  <span className="flex shrink-0 items-center gap-2">
                    <Badge tone={woTone("planned")}>{x.kind}</Badge>
                    <span className="text-xs text-muted">{date(x.at)}</span>
                  </span>
                </li>
              ))}
            </ul>
          )}
        </Card>
      </div>
    </>
  );
}
