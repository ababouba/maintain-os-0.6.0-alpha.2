"use client";

import { Search } from "lucide-react";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";

type Hit = { kind: string; label: string; href: string };

export function CommandPalette({ placeholder, pages }: { placeholder: string; pages: { label: string; href: string }[] }) {
  const router = useRouter();
  const [open, setOpen] = useState(false);
  const [q, setQ] = useState("");
  const [remote, setRemote] = useState<Hit[]>([]);
  const [idx, setIdx] = useState(0);
  const input = useRef<HTMLInputElement>(null);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setOpen((o) => !o);
      }
      if (e.key === "Escape") setOpen(false);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  useEffect(() => {
    if (open) setTimeout(() => input.current?.focus(), 0);
  }, [open]);

  useEffect(() => {
    if (!q.trim()) return;
    const ctrl = new AbortController();
    const h = setTimeout(async () => {
      try {
        const r = await fetch(`/api/v1/search?q=${encodeURIComponent(q)}`, { signal: ctrl.signal });
        if (r.ok) setRemote(((await r.json()) as { results: Hit[] }).results);
      } catch {}
    }, 150);
    return () => {
      clearTimeout(h);
      ctrl.abort();
    };
  }, [q]);

  const local: Hit[] = pages.filter((p) => p.label.toLowerCase().includes(q.toLowerCase())).map((p) => ({ kind: "page", ...p }));
  const hits = [...local, ...(q.trim() ? remote : [])];
  const go = (h?: Hit) => {
    if (!h) return;
    setOpen(false);
    setQ("");
    router.push(h.href);
  };

  return (
    <>
      <button
        type="button"
        onClick={() => setOpen(true)}
        className="flex min-w-0 flex-1 items-center gap-2 rounded-md border border-white/20 bg-white/10 px-3 py-1.5 text-start text-sm text-white/80 hover:bg-white/15 sm:max-w-md"
      >
        <Search className="size-4 shrink-0" aria-hidden />
        <span className="truncate">{placeholder}</span>
        <kbd className="ms-auto hidden rounded bg-white/15 px-1.5 text-xs sm:inline">Ctrl K</kbd>
      </button>
      {open && (
        <div className="fixed inset-0 z-50 flex items-start justify-center bg-slate-900/50 p-4 pt-24" onClick={() => setOpen(false)}>
          <div role="dialog" aria-modal="true" aria-label={placeholder} className="w-full max-w-xl overflow-hidden rounded-lg bg-white shadow-2xl" onClick={(e) => e.stopPropagation()}>
            <input
              ref={input}
              value={q}
              onChange={(e) => {
                setQ(e.target.value);
                setIdx(0);
              }}
              onKeyDown={(e) => {
                if (e.key === "ArrowDown") { e.preventDefault(); setIdx((i) => Math.min(i + 1, hits.length - 1)); }
                if (e.key === "ArrowUp") { e.preventDefault(); setIdx((i) => Math.max(i - 1, 0)); }
                if (e.key === "Enter") go(hits[idx]);
              }}
              placeholder={placeholder}
              aria-label={placeholder}
              className="w-full border-b border-line px-4 py-3 text-base outline-none"
            />
            <ul role="listbox" className="max-h-80 overflow-y-auto py-1">
              {hits.map((h, i) => (
                <li key={`${h.href}-${i}`} role="option" aria-selected={i === idx}>
                  <button type="button" onClick={() => go(h)} onMouseEnter={() => setIdx(i)} className={`flex w-full items-center gap-3 px-4 py-2 text-start text-sm ${i === idx ? "bg-sky-50" : ""}`}>
                    <span className="w-20 shrink-0 text-xs uppercase text-muted">{h.kind.replace("_", " ")}</span>
                    <span className="truncate">{h.label}</span>
                  </button>
                </li>
              ))}
            </ul>
          </div>
        </div>
      )}
    </>
  );
}
