import { and, eq } from "drizzle-orm";
import { db } from "@/db";
import { settings } from "@/db/schema";
import type { Tx } from "./core";

type DbLike = typeof db | Tx;

export async function getSetting<T>(tenantId: string, key: string, fallback: T, d: DbLike = db): Promise<T> {
  const [row] = await d.select().from(settings).where(and(eq(settings.tenantId, tenantId), eq(settings.key, key)));
  return (row?.value as T) ?? fallback;
}

/** Versioned settings write (ADR-0023). */
export async function putSetting(d: DbLike, tenantId: string, key: string, value: unknown, userId?: string | null) {
  const [row] = await d.select().from(settings).where(and(eq(settings.tenantId, tenantId), eq(settings.key, key)));
  if (row) {
    await d.update(settings).set({ value, version: row.version + 1, updatedBy: userId ?? null, updatedAt: new Date() }).where(eq(settings.id, row.id));
  } else {
    await d.insert(settings).values({ tenantId, key, value, updatedBy: userId ?? null });
  }
}
