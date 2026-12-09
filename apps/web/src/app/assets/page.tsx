import { eq } from "drizzle-orm";
import Link from "next/link";
import { db } from "@/db";
import { assets } from "@/db/schema";
import { createAssetAction } from "@/app/actions";
import { Badge, btnPrimary, Card, Field, Flash, Hidden, inputCls, PageHeader, type Tone } from "@/components/ui";
import { pageCtx } from "@/server/page";

type Row = typeof assets.$inferSelect;
const statusTone: Record<string, Tone> = { operating: "green", down: "red", standby: "slate" };

function Tree({ rows, parent, depth, td }: { rows: Row[]; parent: string | null; depth: number; td: (p: string, v: string) => string }) {
  const kids = rows.filter((r) => r.parentId === parent).sort((a, b) => a.code.localeCompare(b.code));
  return (
    <>
      {kids.map((a) => (
        <div key={a.id}>
          <Link href={`/assets/${a.id}`} className="flex items-center gap-3 rounded-md px-2 py-2 text-sm hover:bg-slate-50" style={{ paddingInlineStart: `${depth * 20 + 8}px` }}>
            <span className="bidi-iso w-24 shrink-0 font-semibold">{a.code}</span>
            <span className="min-w-0 flex-1 truncate">{a.name}</span>
            <span className="hidden text-xs text-muted sm:inline">{a.classCode}</span>
            <Badge tone={a.criticality === "A" ? "red" : a.criticality === "B" ? "amber" : "slate"}>{a.criticality}</Badge>
            <Badge tone={statusTone[a.status] ?? "slate"}>{td("asset", a.status)}</Badge>
          </Link>
          <Tree rows={rows} parent={a.id} depth={depth + 1} td={td} />
        </div>
      ))}
    </>
  );
}

export default async function AssetsPage({ searchParams }: { searchParams: Promise<{ error?: string }> }) {
  const { error } = await searchParams;
  const p = await pageCtx();
  const { ctx, t, td } = p;
  const rows = await db.select().from(assets).where(eq(assets.tenantId, ctx.tenantId));
  return (
    <>
      <PageHeader title={t("assets.title")} />
      <Flash error={error} />
      <div className="grid gap-4 xl:grid-cols-[1fr_340px]">
        <Card>
          <Tree rows={rows} parent={null} depth={0} td={td} />
        </Card>
        {p.can("asset.write") && (
          <Card title={t("assets.new")}>
            <form action={createAssetAction} className="space-y-3">
              <Hidden name="path" value="/assets" />
              <Field label={t("common.code")}><input name="code" required className={inputCls} /></Field>
              <Field label={t("common.name")}><input name="name" required className={inputCls} /></Field>
              <div className="grid grid-cols-2 gap-3">
                <Field label={t("assets.class")}><input name="classCode" placeholder="PUMP" className={inputCls} /></Field>
                <Field label={t("common.criticality")}>
                  <select name="criticality" className={inputCls} defaultValue="C">
                    {["A", "B", "C"].map((c) => <option key={c} value={c}>{td("crit", c)}</option>)}
                  </select>
                </Field>
              </div>
              <Field label={t("assets.parent")}>
                <select name="parentId" className={inputCls} defaultValue="">
                  <option value="">{t("common.none")}</option>
                  {rows.map((r) => <option key={r.id} value={r.id}>{r.code} – {r.name}</option>)}
                </select>
              </Field>
              <Field label={t("common.location")}><input name="location" className={inputCls} /></Field>
              <button className={btnPrimary}>{t("common.create")}</button>
            </form>
          </Card>
        )}
      </div>
    </>
  );
}
