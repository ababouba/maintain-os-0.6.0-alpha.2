import { and, eq, inArray } from "drizzle-orm";
import { notifications, users } from "@/db/schema";
import type { Role } from "./authz";
import type { Tx } from "./core";

type N = { title: string; body?: string; href?: string; ackRequired?: boolean; escalateMinutes?: number };

export async function notifyUsers(tx: Tx, tenantId: string, userIds: string[], n: N) {
  if (!userIds.length) return;
  const escalateAt = n.ackRequired ? new Date(Date.now() + (n.escalateMinutes ?? 15) * 60_000) : null;
  await tx.insert(notifications).values(
    userIds.map((userId) => ({
      tenantId, userId, title: n.title, body: n.body ?? null, href: n.href ?? null,
      ackRequired: !!n.ackRequired, escalateAt,
    })),
  );
}

export async function notifyRoles(tx: Tx, tenantId: string, roles: Role[], n: N) {
  const rows = await tx.select({ id: users.id }).from(users).where(and(eq(users.tenantId, tenantId), inArray(users.role, roles)));
  await notifyUsers(tx, tenantId, rows.map((r) => r.id), n);
}
