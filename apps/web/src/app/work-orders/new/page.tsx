import { eq } from "drizzle-orm";
import { db } from "@/db";
import { assets, users } from "@/db/schema";
import { createWorkOrderAction } from "@/app/actions";
import { btnPrimary, Card, Field, Flash, Hidden, inputCls, PageHeader } from "@/components/ui";
import { pageCtx } from "@/server/page";
import { WO_TYPES } from "@/server/workflow";

export default async function NewWorkOrder({ searchParams }: { searchParams: Promise<{ error?: string; asset?: string }> }) {
  const { error, asset } = await searchParams;
  const p = await pageCtx();
  const { ctx, t, td } = p;
  const list = await db.select().from(assets).where(eq(assets.tenantId, ctx.tenantId)).orderBy(assets.code);
  const techs = await db.select().from(users).where(eq(users.tenantId, ctx.tenantId));
  if (!p.can("wo.create")) return <Flash error={t("err.forbidden")} />;
  return (
    <>
      <PageHeader title={t("wo.new")} />
      <Flash error={error} />
      <Card className="max-w-2xl">
        <form action={createWorkOrderAction} className="space-y-3">
          <Hidden name="path" value="/work-orders/new" />
          <Field label={t("common.asset")}>
            <select name="assetId" required className={inputCls} defaultValue={asset ?? ""}>
              <option value="" disabled>—</option>
              {list.map((a) => <option key={a.id} value={a.id}>{a.code} – {a.name}</option>)}
            </select>
          </Field>
          <Field label={t("common.title")}><input name="title" required minLength={3} className={inputCls} /></Field>
          <Field label={t("common.description")}><textarea name="description" rows={3} className={inputCls} /></Field>
          <div className="grid gap-3 sm:grid-cols-3">
            <Field label={t("common.type")}>
              <select name="type" className={inputCls} defaultValue="corrective">
                {WO_TYPES.map((x) => <option key={x} value={x}>{td("wot", x)}</option>)}
              </select>
            </Field>
            <Field label={t("common.priority")}>
              <select name="priority" className={inputCls} defaultValue="3">
                {[1, 2, 3, 4].map((n) => <option key={n} value={n}>{td("prio", String(n))}</option>)}
              </select>
            </Field>
            <Field label={t("common.assignee")}>
              <select name="assignedTo" className={inputCls} defaultValue="">
                <option value="">{t("common.none")}</option>
                {techs.filter((u) => u.role === "technician").map((u) => <option key={u.id} value={u.id}>{u.name}</option>)}
              </select>
            </Field>
          </div>
          <label className="flex items-center gap-2 text-sm"><input type="checkbox" name="permitRequired" /> {t("wo.permitRequired")}</label>
          <button className={btnPrimary}>{t("common.create")}</button>
        </form>
      </Card>
    </>
  );
}
