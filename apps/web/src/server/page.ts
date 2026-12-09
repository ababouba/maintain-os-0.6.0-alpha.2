import { dynKey, fmtDate, fmtNum, t, type Key } from "@/i18n";
import { can, type Permission } from "./authz";
import { getCtx } from "./ctx";

/** Convenience for server components: tenant context plus locale-bound helpers. */
export async function pageCtx() {
  const ctx = await getCtx();
  const L = ctx.locale;
  return {
    ctx,
    t: (k: Key, p?: Record<string, string | number>) => t(L, k, p),
    td: (prefix: string, v: string) => t(L, dynKey(prefix, v)),
    date: (d: Date | null | undefined, time = true) => fmtDate(L, d, time),
    num: (n: number | null | undefined, digits = 1) => fmtNum(L, n, digits),
    can: (p: Permission) => can(ctx.user.role, p),
  };
}

export type PageCtx = Awaited<ReturnType<typeof pageCtx>>;
