"use client";

import { usePathname } from "next/navigation";

export function PathField() {
  const path = usePathname();
  return <input type="hidden" name="path" value={path} />;
}

export function AutoSelect({
  action, name, value, options, label,
}: {
  action: (fd: FormData) => void | Promise<void>;
  name: string;
  value: string;
  options: { value: string; label: string }[];
  label: string;
}) {
  return (
    <form action={action}>
      <PathField />
      <select
        name={name}
        defaultValue={value}
        aria-label={label}
        onChange={(e) => e.currentTarget.form?.requestSubmit()}
        className="rounded-md border border-white/20 bg-white/10 px-2 py-1 text-sm text-white [&>option]:text-slate-900"
      >
        {options.map((o) => (
          <option key={o.value} value={o.value}>
            {o.label}
          </option>
        ))}
      </select>
    </form>
  );
}
