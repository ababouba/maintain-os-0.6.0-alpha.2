"use client";

import { Activity, Bell, Bot, CalendarClock, ClipboardList, Factory, Inbox, LayoutDashboard, Package, ScrollText, Settings } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";

const ICONS = { dashboard: LayoutDashboard, assets: Factory, requests: Inbox, wo: ClipboardList, pm: CalendarClock, inventory: Package, signals: Activity, agents: Bot, audit: ScrollText, notifications: Bell, settings: Settings };
export type NavItem = { href: string; label: string; icon: keyof typeof ICONS; badge?: number };

export function Sidebar({ items }: { items: NavItem[] }) {
  const path = usePathname();
  return (
    <nav aria-label="Primary" className="flex w-14 shrink-0 flex-col gap-1 overflow-y-auto bg-rail px-2 py-3 text-rail-ink lg:w-56">
      {items.map((it) => {
        const Icon = ICONS[it.icon];
        const active = it.href === "/" ? path === "/" : path.startsWith(it.href);
        return (
          <Link
            key={it.href}
            href={it.href}
            aria-current={active ? "page" : undefined}
            title={it.label}
            className={`relative flex items-center gap-3 rounded-md px-2.5 py-2 text-sm hover:bg-white/10 ${active ? "bg-white/15 font-semibold text-white" : ""}`}
          >
            <Icon className="size-5 shrink-0" aria-hidden />
            <span className="hidden truncate lg:inline">{it.label}</span>
            {it.badge ? (
              <span className="ms-auto hidden min-w-5 rounded-full bg-amber-400 px-1.5 text-center text-xs font-bold text-slate-900 lg:inline">{it.badge}</span>
            ) : null}
          </Link>
        );
      })}
    </nav>
  );
}
