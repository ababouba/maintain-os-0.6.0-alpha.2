import { and, eq, isNull, sql } from "drizzle-orm";
import type { Metadata } from "next";
import type { ReactNode } from "react";
import { db } from "@/db";
import { notifications, signals, users } from "@/db/schema";
import { AgentDock } from "@/components/AgentDock";
import { CommandPalette } from "@/components/CommandPalette";
import { AutoSelect } from "@/components/PathField";
import { Sidebar, type NavItem } from "@/components/Sidebar";
import { dirOf, LOCALE_LABEL, LOCALES } from "@/i18n";
import { isKilled } from "@/server/agents";
import { pageCtx } from "@/server/page";
import { setLocale, setUser } from "./actions";
import { PathField } from "@/components/PathField";
import "./globals.css";

export const metadata: Metadata = {
  title: "Maintain OS – CMMS",
  description: "Chat-fused CMMS with read-only OT signals and governed agents.",
};
export const dynamic = "force-dynamic";

export default async function RootLayout({ children }: { children: ReactNode }) {
  const p = await pageCtx();
  const { ctx, t } = p;

  const [unread] = await db
    .select({ n: sql<number>`count(*)::int` })
    .from(notifications)
    .where(and(eq(notifications.userId, ctx.user.id), isNull(notifications.readAt)));
  const sigRows = await db.select({ lastAt: signals.lastAt }).from(signals).where(eq(signals.tenantId, ctx.tenantId));
  const killed = await isKilled(ctx.tenantId);
  const roster = await db.select().from(users).where(eq(users.tenantId, ctx.tenantId));
  const fresh = sigRows.filter((s) => s.lastAt).length;

  const nav: NavItem[] = [
    { href: "/", label: t("nav.dashboard"), icon: "dashboard" },
    { href: "/assets", label: t("nav.assets"), icon: "assets" },
    { href: "/requests", label: t("nav.requests"), icon: "requests" },
    { href: "/work-orders", label: t("nav.workOrders"), icon: "wo" },
    { href: "/preventive", label: t("nav.preventive"), icon: "pm" },
    { href: "/inventory", label: t("nav.inventory"), icon: "inventory" },
    { href: "/signals", label: t("nav.signals"), icon: "signals" },
    { href: "/agents", label: t("nav.agents"), icon: "agents" },
    { href: "/audit", label: t("nav.audit"), icon: "audit" },
    { href: "/notifications", label: t("nav.notifications"), icon: "notifications", badge: unread.n },
    { href: "/settings", label: t("nav.settings"), icon: "settings" },
  ];

  return (
    <html lang={ctx.locale === "zh" ? "zh-Hans" : ctx.locale} dir={dirOf(ctx.locale)}>
      <body className="flex h-screen flex-col overflow-hidden antialiased">
        <a href="#content" className="sr-only focus:not-sr-only focus:absolute focus:z-50 focus:bg-white focus:p-2">
          {t("shell.skip")}
        </a>
        <header className="flex items-center gap-3 bg-rail px-3 py-2 text-white">
          <div className="hidden shrink-0 sm:block">
            <div className="text-sm font-bold leading-tight">{t("app.name")}</div>
          </div>
          <CommandPalette placeholder={t("shell.palette")} pages={nav.map((n) => ({ label: n.label, href: n.href }))} />
          <div className="ms-auto flex items-center gap-2">
            <span title={t("sig.readOnly")} className="hidden items-center gap-1.5 rounded-full bg-emerald-500/20 px-2.5 py-1 text-xs font-medium text-emerald-200 md:inline-flex">
              <span className="size-1.5 rounded-full bg-emerald-400" aria-hidden />
              {t("shell.otBadge")} · {t("sig.readOnly")} · {fresh}
            </span>
            {killed && <span className="rounded-full bg-red-500 px-2.5 py-1 text-xs font-bold">{t("shell.killOn")}</span>}
            <form action={setLocale} className="flex overflow-hidden rounded-md border border-white/20" aria-label={t("common.language")}>
              <PathField />
              {LOCALES.map((l) => (
                <button key={l} name="locale" value={l} aria-pressed={l === ctx.locale} className={`px-2 py-1 text-xs ${l === ctx.locale ? "bg-white text-slate-900" : "hover:bg-white/10"}`}>
                  {LOCALE_LABEL[l]}
                </button>
              ))}
            </form>
            <AutoSelect
              action={setUser}
              name="uid"
              value={ctx.user.id}
              label={t("shell.demoUser")}
              options={roster.map((u) => ({ value: u.id, label: `${u.name} · ${t(`role.${u.role}` as never)}` }))}
            />
          </div>
        </header>
        <div className="flex min-h-0 flex-1">
          <Sidebar items={nav} />
          <main id="content" className="min-w-0 flex-1 overflow-y-auto p-6">
            {children}
          </main>
          <AgentDock labels={{ title: t("agt.dock.title"), placeholder: t("agt.dock.placeholder"), send: t("agt.dock.send"), hint: t("agt.dock.hint") }} />
        </div>
        <footer className="flex items-center gap-4 border-t border-line bg-white px-3 py-1 text-xs text-muted">
          <span>{t("shell.tenant")}: Demo Plant Co.</span>
          <span>{ctx.user.name} ({t(`role.${ctx.user.role}` as never)})</span>
          <span className="bidi-iso ms-auto">trace {ctx.traceId.slice(0, 8)}</span>
        </footer>
      </body>
    </html>
  );
}
