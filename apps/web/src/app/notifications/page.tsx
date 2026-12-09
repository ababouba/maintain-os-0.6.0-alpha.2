import { and, desc, eq } from "drizzle-orm";
import Link from "next/link";
import { db } from "@/db";
import { notifications } from "@/db/schema";
import { ackAction, markAllReadAction } from "@/app/actions";
import { Badge, btn, Card, Empty, Hidden, PageHeader } from "@/components/ui";
import { pageCtx } from "@/server/page";

export default async function NotificationsPage() {
  const p = await pageCtx();
  const { ctx, t, date } = p;
  const rows = await db.select().from(notifications).where(and(eq(notifications.tenantId, ctx.tenantId), eq(notifications.userId, ctx.user.id))).orderBy(desc(notifications.createdAt)).limit(50);
  return (
    <>
      <PageHeader title={t("not.title")} actions={<form action={markAllReadAction}><Hidden name="path" value="/notifications" /><button className={btn}>{t("not.markAll")}</button></form>} />
      <Card>
        {rows.length === 0 ? <Empty text={t("not.empty")} /> : (
          <ul className="divide-y divide-line">
            {rows.map((n) => (
              <li key={n.id} className={`flex flex-wrap items-start justify-between gap-3 py-3 text-sm ${n.readAt ? "opacity-70" : ""}`}>
                <div className="min-w-0">
                  <div className="flex flex-wrap items-center gap-2 font-medium">
                    {n.href ? <Link href={n.href} className="hover:underline">{n.title}</Link> : n.title}
                    {n.ackRequired && !n.ackAt && <Badge tone="amber">{t("not.ackRequired")}</Badge>}
                    {n.escalated && <Badge tone="red">{t("not.escalated")}</Badge>}
                  </div>
                  {n.body && <div className="text-muted">{n.body}</div>}
                  <div className="text-xs text-muted">{date(n.createdAt)}</div>
                </div>
                {n.ackRequired && !n.ackAt && <form action={ackAction}><Hidden name="path" value="/notifications" /><Hidden name="id" value={n.id} /><button className={btn}>{t("not.ack")}</button></form>}
              </li>
            ))}
          </ul>
        )}
      </Card>
    </>
  );
}
