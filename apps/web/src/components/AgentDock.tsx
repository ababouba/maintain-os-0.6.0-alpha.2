"use client";

import { Bot, ChevronsLeft, ChevronsRight, Send } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useRef, useState, type ReactNode } from "react";

type Card =
  | { type: "navigate"; href: string; label: string }
  | { type: "work_order_list"; items: { id: string; number: string; title: string; status: string; priority: number; assetCode: string }[] }
  | { type: "asset_summary"; id: string; code: string; name: string; status: string; criticality: string; signals: { name: string; value: number | null; unit: string }[] }
  | { type: "kpi_tile"; label: string; value: string; definition: string }
  | { type: "proposal_confirm"; proposalId: string; title: string; href: string }
  | { type: "notice"; tone: "info" | "warn"; text: string };

type Msg = { role: "user" | "agent"; text: string; cards?: Card[] };

// Typed component registry: the dock can only render these known card types, never raw HTML (ADR-0013).
const REGISTRY: { [K in Card["type"]]: (c: Extract<Card, { type: K }>) => ReactNode } = {
  navigate: (c) => (
    <Link href={c.href} className="inline-block rounded-md bg-brand px-2.5 py-1 text-xs font-medium text-white">
      → {c.label}
    </Link>
  ),
  work_order_list: (c) => (
    <ul className="divide-y divide-line rounded-md border border-line bg-white text-xs">
      {c.items.length === 0 && <li className="p-2 text-muted">—</li>}
      {c.items.map((w) => (
        <li key={w.id}>
          <Link href={`/work-orders/${w.id}`} className="flex items-center justify-between gap-2 p-2 hover:bg-slate-50">
            <span className="truncate"><span className="bidi-iso font-semibold">{w.number}</span> {w.title}</span>
            <span className="bidi-iso shrink-0 text-muted">{w.assetCode}</span>
          </Link>
        </li>
      ))}
    </ul>
  ),
  asset_summary: (c) => (
    <div className="rounded-md border border-line bg-white p-2 text-xs">
      <Link href={`/assets/${c.id}`} className="font-semibold text-brand"><span className="bidi-iso">{c.code}</span> – {c.name}</Link>
      <div className="text-muted">{c.status} · {c.criticality}</div>
      <ul className="mt-1 space-y-0.5">
        {c.signals.map((s) => (
          <li key={s.name} className="flex justify-between"><span>{s.name}</span><span className="bidi-iso">{s.value === null ? "—" : s.value.toFixed(2)} {s.unit}</span></li>
        ))}
      </ul>
    </div>
  ),
  kpi_tile: (c) => (
    <div className="rounded-md border border-line bg-white p-2 text-xs" title={c.definition}>
      <div className="text-muted">{c.label}</div>
      <div className="text-lg font-semibold">{c.value}</div>
    </div>
  ),
  proposal_confirm: (c) => (
    <Link href={c.href} className="block rounded-md border border-amber-300 bg-amber-50 p-2 text-xs">
      <span className="font-semibold">{c.title}</span>
      <span className="block text-muted">→ Agent hub</span>
    </Link>
  ),
  notice: (c) => <div className={`rounded-md p-2 text-xs ${c.tone === "warn" ? "bg-amber-50" : "bg-sky-50"}`}>{c.text}</div>,
};

function renderCard(c: Card, i: number) {
  const fn = REGISTRY[c.type] as ((c: Card) => ReactNode) | undefined;
  return fn ? <div key={i}>{fn(c)}</div> : null; // unknown types are dropped
}

export function AgentDock({ labels }: { labels: { title: string; placeholder: string; send: string; hint: string } }) {
  const path = usePathname();
  const [open, setOpen] = useState(true);
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const end = useRef<HTMLDivElement>(null);

  async function send(e: React.FormEvent) {
    e.preventDefault();
    const message = text.trim();
    if (!message || busy) return;
    setText("");
    setMsgs((m) => [...m, { role: "user", text: message }]);
    setBusy(true);
    try {
      const r = await fetch("/api/v1/agent/chat", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ message, context: { path } }) });
      const j = await r.json();
      setMsgs((m) => [...m, r.ok ? { role: "agent", text: j.text, cards: j.cards } : { role: "agent", text: j.detail ?? "Error" }]);
    } catch {
      setMsgs((m) => [...m, { role: "agent", text: "Network error" }]);
    } finally {
      setBusy(false);
      setTimeout(() => end.current?.scrollIntoView({ behavior: "smooth" }), 50);
    }
  }

  return (
    <aside aria-label={labels.title} className="flex shrink-0 border-s border-line bg-panel">
      <button
        type="button"
        onClick={() => setOpen((o) => !o)}
        aria-expanded={open}
        aria-label={labels.title}
        className="flex w-10 flex-col items-center gap-3 border-e border-line bg-slate-50 py-3 text-muted hover:text-brand"
      >
        <Bot className="size-5" aria-hidden />
        {open ? <ChevronsRight className="size-4 rtl:rotate-180" aria-hidden /> : <ChevronsLeft className="size-4 rtl:rotate-180" aria-hidden />}
      </button>
      {open && (
        <div className="hidden w-80 flex-col lg:flex">
          <header className="border-b border-line px-3 py-2.5">
            <h2 className="text-sm font-semibold">{labels.title}</h2>
            <p className="bidi-iso mt-0.5 truncate text-xs text-muted">{labels.hint} {path}</p>
          </header>
          <div className="flex-1 space-y-3 overflow-y-auto p-3" aria-live="polite">
            {msgs.map((m, i) => (
              <div key={i} className={m.role === "user" ? "text-end" : ""}>
                <div className={`inline-block max-w-full rounded-lg px-3 py-2 text-sm ${m.role === "user" ? "bg-brand text-white" : "bg-slate-100"}`}>{m.text}</div>
                {m.cards && m.cards.length > 0 && <div className="mt-2 space-y-2 text-start">{m.cards.map(renderCard)}</div>}
              </div>
            ))}
            <div ref={end} />
          </div>
          <form onSubmit={send} className="flex items-end gap-2 border-t border-line p-3">
            <textarea
              value={text}
              onChange={(e) => setText(e.target.value)}
              onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); e.currentTarget.form?.requestSubmit(); } }}
              placeholder={labels.placeholder}
              aria-label={labels.placeholder}
              rows={3}
              className="min-w-0 flex-1 resize-none rounded-md border border-line px-2 py-1.5 text-sm"
            />
            <button type="submit" disabled={busy} aria-label={labels.send} className="rounded-md bg-brand p-2 text-white disabled:opacity-50">
              <Send className="size-4 rtl:-scale-x-100" aria-hidden />
            </button>
          </form>
        </div>
      )}
    </aside>
  );
}
