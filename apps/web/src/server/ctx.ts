import { randomBytes } from "node:crypto";
import { and, asc, eq } from "drizzle-orm";
import { cookies, headers } from "next/headers";
import { db } from "@/db";
import { tenants, users } from "@/db/schema";
import { isLocale, negotiate, type Locale } from "@/i18n";
import type { Role } from "./authz";
import { ensureReady } from "./bootstrap";
import type { Ctx } from "./core";

let tenantCache: string | undefined;

export function parseTrace(traceparent?: string | null) {
  const m = traceparent?.match(/^[\da-f]{2}-([\da-f]{32})-[\da-f]{16}-[\da-f]{2}$/i);
  return m ? m[1] : randomBytes(16).toString("hex");
}

/** Tenant context for requests (RLS-style scoping is applied by every query using ctx.tenantId). */
export async function getCtx(traceId?: string): Promise<Ctx> {
  await ensureReady();
  if (!tenantCache) {
    const [t] = await db.select({ id: tenants.id }).from(tenants).where(eq(tenants.slug, "demo")).limit(1);
    tenantCache = t.id;
  }
  const tenantId = tenantCache;
  const jar = await cookies();
  const uid = jar.get("uid")?.value;
  let user = uid
    ? (await db.select().from(users).where(and(eq(users.id, uid), eq(users.tenantId, tenantId))).limit(1))[0]
    : undefined;
  if (!user) {
    user = (await db.select().from(users).where(and(eq(users.tenantId, tenantId), eq(users.role, "admin"))).orderBy(asc(users.createdAt)).limit(1))[0];
  }
  const cookieLocale = jar.get("locale")?.value;
  let locale: Locale;
  if (isLocale(cookieLocale)) locale = cookieLocale;
  else if (user.locale && isLocale(user.locale)) locale = user.locale;
  else locale = negotiate((await headers()).get("accept-language"));
  return {
    tenantId,
    user: { id: user.id, name: user.name, role: user.role as Role, locale: isLocale(user.locale) ? user.locale : "en" },
    locale,
    traceId: traceId ?? randomBytes(16).toString("hex"),
  };
}
