import { randomUUID } from "node:crypto";
import { and, asc, eq } from "drizzle-orm";
import { ShieldAlert } from "lucide-react";
import Link from "next/link";
import { notFound } from "next/navigation";
import { db } from "@/db";
import { assets, comments, failureCodes, inventoryItems, safetyTemplates, stock, stockMovements, users, woLabor, workOrders } from "@/db/schema";
import { assignAction, commentAction, issuePartAction, laborAction, permitAction, transitionAction } from "@/app/actions";
import { Badge, btn, btnDanger, btnPrimary, Card, Empty, Field, Flash, Hidden, inputCls, PageHeader, prioTone, woTone } from "@/components/ui";
import { can } from "@/server/authz";
import { sha256 } from "@/server/kernel";
import { pageCtx } from "@/server/page";
import { availableActions, type WoStatus } from "@/server/workflow";

export default async function WorkOrderPage({ params, searchParams }: { params: Promise<{ id: string }>; searchParams: Promise<{ error?: string }> }) {
  const { id } = await params;
  const { error } = await searchParams;
  const p = await pageCtx();
  const { ctx, t, td, date, num } = p;
  if (!/^[0-9a-f-]{36}$/i.test(id)) notFound();
  const [wo] = await db.select().from(workOrders).where(and(eq(workOrders.id, id), eq(workOrders.tenantId, ctx.tenantId)));
  if (!wo) notFound();
  const [asset] = await db.select().from(assets).where(eq(assets.id, wo.assetId));
  const path = `/work-orders/${id}`;

  const [codes, thread, labor, moves, items, roster, tpl] = await Promise.all([
    db.select().from(failureCodes).where(eq(failureCodes.tenantId, ctx.tenantId)),
    db.select({ c: comments, author: users.name }).from(comments).leftJoin(users, eq(users.id, comments.authorId)).where(and(eq(comments.entityType, "work_order"), eq(comments.entityId, id))).orderBy(asc(comments.createdAt)),
    db.select({ l: woLabor, name: users.name }).from(woLabor).leftJoin(users, eq(users.id, woLabor.userId)).where(eq(woLabor.workOrderId, id)),
    db.select({ m: stockMovements, sku: inventoryItems.sku, name: inventoryItems.name }).from(stockMovements).innerJoin(inventoryItems, eq(inventoryItems.id, stockMovements.itemId)).where(eq(stockMovements.workOrderId, id)),
    db.select({ i: inventoryItems, onHand: stock.onHand, reserved: stock.reserved }).from(inventoryItems).innerJoin(stock, eq(stock.itemId, inventoryItems.id)).where(eq(inventoryItems.tenantId, ctx.tenantId)),
    db.select().from(users).where(eq(users.tenantId, ctx.tenantId)),
    db.select().from(safetyTemplates).where(and(eq(safetyTemplates.tenantId, ctx.tenantId), eq(safetyTemplates.code, "permit_required"), eq(safetyTemplates.locale, ctx.locale))),
  ]);
  const forClass = (kind: string) => codes.filter((c) => c.kind === kind && (!c.classCode || c.classCode === asset.classCode));
  const actions = availableActions(wo.status as WoStatus, wo.type).filter((a) => can(ctx.user.role, a.perm));
  const assignee = roster.find((u) => u.id === wo.assignedTo)?.name;
  const tplOk = tpl[0] && sha256(tpl[0].text) === tpl[0].hash;
  const idem = randomUUID();
  const canPermit = can(ctx.user.role, "safety.permit");

  const base = (extra: Record<string, string> = {}) => (
    <>
      <Hidden name="path" value={path} />
      <Hidden name="id" value={id} />
      <Hidden name="version" value={wo.version} />
      {Object.entries(extra).map(([k, v]) => <Hidden key={k} name={k} value={v} />)}
    </>
  );

  return (
    <>
      <PageHeader
        title={`${wo.number} – ${wo.title}`}
        subtitle={`${asset.code} · ${td("wot", wo.type)} · v${wo.version}`}
        actions={<><Badge tone={prioTone(wo.priority)}>{td("prio", String(wo.priority))}</Badge><Badge tone={woTone(wo.status)}>{td("wos", wo.status)}</Badge><Link className={btn} href="/work-orders">{t("common.back")}</Link></>}
      />
      <Flash error={error} />

      {wo.permitRequired && (
        <div role="alert" className="mb-4 flex gap-3 rounded-lg border-2 border-red-500 bg-red-50 p-4 text-red-900">
          <ShieldAlert className="mt-0.5 size-6 shrink-0" aria-hidden />
          <div>
            <div className="text-xs font-bold uppercase">{t("wo.safety")} · {t("wo.permitStatus")}: {td("permit", wo.permitStatus)}</div>
            <p className="mt-1 text-sm font-medium">{tplOk ? tpl[0].text : t("safety.fallback")}</p>
            {tpl[0] && <p className="mt-1 text-xs opacity-70">{tplOk ? `${t("set.hashOk")} · ${t("set.approvedBy")}: ${tpl[0].approvedBy}` : t("set.hashBad")}</p>}
          </div>
        </div>
      )}

      <div className="grid gap-4 lg:grid-cols-3">
        <div className="space-y-4 lg:col-span-2">
          <Card title={t("common.details")}>
            <p className="whitespace-pre-line text-sm">{wo.description || "—"}</p>
            <dl className="mt-3 grid grid-cols-2 gap-x-4 gap-y-1 text-sm sm:grid-cols-4">
              <dt className="text-muted">{t("common.asset")}</dt><dd><Link className="text-brand" href={`/assets/${asset.id}`}><span className="bidi-iso">{asset.code}</span></Link></dd>
              <dt className="text-muted">{t("common.due")}</dt><dd>{date(wo.dueAt)}</dd>
              <dt className="text-muted">{t("wo.scheduledStart")}</dt><dd>{date(wo.scheduledStart)}</dd>
              <dt className="text-muted">{t("common.assignee")}</dt><dd>{assignee ?? "—"}</dd>
            </dl>
            {wo.sourceEventId && <p className="mt-2 text-xs text-muted">{t("wo.fromEvent")} → <Link href="/signals" className="text-brand">{t("nav.signals")}</Link></p>}
            {wo.emergencyReason && <p className="mt-2 text-sm"><b>{t("wo.emergencyReason")}:</b> {wo.emergencyReason}</p>}
            {wo.completedAt && (
              <div className="mt-3 rounded-md bg-slate-50 p-3 text-sm">
                <div className="font-semibold">{t("wo.completion")} · {date(wo.completedAt)}</div>
                <div>{wo.completionNotes}</div>
                {wo.failureMode && <div className="mt-1 text-muted">{codes.find((c) => c.kind === "mode" && c.code === wo.failureMode)?.name} / {codes.find((c) => c.kind === "cause" && c.code === wo.failureCause)?.name} / {codes.find((c) => c.kind === "remedy" && c.code === wo.remedy)?.name}</div>}
              </div>
            )}
          </Card>

          {actions.length > 0 && (
            <Card title={t("common.actions")}>
              <div className="space-y-4">
                {actions.map((a) => {
                  if (a.action === "schedule")
                    return (
                      <form key={a.action} action={transitionAction} className="flex flex-wrap items-end gap-2">
                        {base({ action: "schedule" })}
                        <Field label={t("wo.scheduledStart")}><input type="datetime-local" name="scheduledStart" required className={inputCls} /></Field>
                        <button className={btn}>{t("act.schedule")}</button>
                      </form>
                    );
                  if (a.action === "emergency_start")
                    return (
                      <form key={a.action} action={transitionAction} className="flex flex-wrap items-end gap-2">
                        {base({ action: "emergency_start" })}
                        <Field label={t("wo.emergencyReason")}><input name="emergencyReason" required minLength={5} className={`${inputCls} w-64`} /></Field>
                        <button className={btnDanger}>{t("act.emergency_start")}</button>
                      </form>
                    );
                  if (a.action === "complete")
                    return (
                      <form key={a.action} action={transitionAction} className="space-y-3 rounded-md border border-line p-3">
                        {base({ action: "complete" })}
                        <div className="text-sm font-semibold">{t("wo.completion")}</div>
                        <div className="grid gap-3 sm:grid-cols-3">
                          {(["mode", "cause", "remedy"] as const).map((kind) => (
                            <Field key={kind} label={t(kind === "mode" ? "wo.failureMode" : kind === "cause" ? "wo.failureCause" : "wo.remedy")}>
                              <select name={kind === "mode" ? "failureMode" : kind === "cause" ? "failureCause" : "remedy"} className={inputCls} defaultValue="">
                                <option value="">—</option>
                                {forClass(kind).map((c) => <option key={c.code} value={c.code}>{c.name}</option>)}
                              </select>
                            </Field>
                          ))}
                        </div>
                        <Field label={t("wo.notes")}><textarea name="notes" required rows={2} className={inputCls} /></Field>
                        <button className={btnPrimary}>{t("act.complete")}</button>
                      </form>
                    );
                  return null;
                })}
                <div className="flex flex-wrap gap-2">
                  {actions.filter((a) => !["schedule", "emergency_start", "complete"].includes(a.action)).map((a) => (
                    <form key={a.action} action={transitionAction}>
                      {base({ action: a.action })}
                      <button className={a.action === "cancel" ? btn : btnPrimary}>{t(`act.${a.action}` as never)}</button>
                    </form>
                  ))}
                </div>
              </div>
            </Card>
          )}

          <Card title={t("wo.comments")}>
            {thread.length === 0 ? <Empty text={t("common.noData")} /> : (
              <ul className="space-y-3">
                {thread.map(({ c, author }) => (
                  <li key={c.id} className="text-sm">
                    <div className="text-xs text-muted">{c.authorType === "agent" ? "🤖 agent" : author} · {date(c.createdAt)}</div>
                    <div className="whitespace-pre-line">{c.body}</div>
                  </li>
                ))}
              </ul>
            )}
            {p.can("wo.comment") && (
              <form action={commentAction} className="mt-3 flex gap-2">
                {base()}
                <input name="body" required aria-label={t("wo.addComment")} placeholder={t("wo.addComment")} className={inputCls} />
                <button className={btn}>{t("common.submit")}</button>
              </form>
            )}
          </Card>
        </div>

        <div className="space-y-4">
          {wo.permitRequired && (
            <Card title={t("wo.permitStatus")}>
              <Badge tone={wo.permitStatus === "issued" ? "green" : wo.permitStatus === "closed" ? "slate" : "amber"}>{td("permit", wo.permitStatus)}</Badge>
              <div className="mt-3 flex flex-wrap gap-2">
                {wo.permitStatus === "none" && <form action={permitAction}>{base({ step: "request" })}<button className={btn}>{t("wo.requestPermit")}</button></form>}
                {wo.permitStatus === "requested" && canPermit && <form action={permitAction}>{base({ step: "issue" })}<button className={btnPrimary}>{t("wo.issuePermit")}</button></form>}
                {wo.permitStatus === "issued" && canPermit && <form action={permitAction}>{base({ step: "close" })}<button className={btn}>{t("wo.closePermit")}</button></form>}
              </div>
            </Card>
          )}
          {p.can("wo.plan") && (
            <Card title={t("common.assignee")}>
              <form action={assignAction} className="flex gap-2">
                {base()}
                <select name="userId" defaultValue={wo.assignedTo ?? ""} aria-label={t("common.assignee")} className={inputCls}>
                  <option value="">{t("common.none")}</option>
                  {roster.filter((u) => u.role === "technician").map((u) => <option key={u.id} value={u.id}>{u.name}</option>)}
                </select>
                <button className={btn}>{t("common.save")}</button>
              </form>
            </Card>
          )}
          <Card title={t("wo.parts")}>
            {moves.length === 0 ? <Empty text={t("common.noData")} /> : (
              <ul className="mb-3 divide-y divide-line text-sm">
                {moves.map(({ m, sku, name }) => <li key={m.id} className="flex justify-between py-1.5"><span><span className="bidi-iso font-medium">{sku}</span> {name}</span><span>×{num(m.qty, 2)}</span></li>)}
              </ul>
            )}
            {["in_progress", "on_hold"].includes(wo.status) && p.can("inventory.issue") && (
              <form action={issuePartAction} className="space-y-2">
                {base({ workOrderId: id, idem })}
                <select name="itemId" required aria-label={t("wo.issuePart")} className={inputCls} defaultValue="">
                  <option value="" disabled>{t("wo.noPart")}</option>
                  {items.map(({ i, onHand, reserved }) => <option key={i.id} value={i.id}>{i.sku} ({num(onHand - reserved, 1)})</option>)}
                </select>
                <div className="flex gap-2">
                  <input name="qty" type="number" min="0.01" step="any" defaultValue={1} required aria-label={t("common.qty")} className={inputCls} />
                  <button className={btn}>{t("wo.issuePart")}</button>
                </div>
              </form>
            )}
          </Card>
          <Card title={t("wo.labor")}>
            {labor.length === 0 ? <Empty text={t("common.noData")} /> : (
              <ul className="mb-3 divide-y divide-line text-sm">
                {labor.map(({ l, name }) => <li key={l.id} className="flex justify-between py-1.5"><span>{name}</span><span>{num(l.hours, 2)} h</span></li>)}
              </ul>
            )}
            {["in_progress", "on_hold", "completed"].includes(wo.status) && p.can("wo.execute") && (
              <form action={laborAction} className="flex gap-2">
                {base()}
                <input name="hours" type="number" min="0.25" max="24" step="0.25" required aria-label={t("common.hours")} placeholder={t("common.hours")} className={inputCls} />
                <button className={btn}>{t("wo.addLabor")}</button>
              </form>
            )}
          </Card>
        </div>
      </div>
    </>
  );
}
