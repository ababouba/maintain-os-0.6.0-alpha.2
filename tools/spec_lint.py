#!/usr/bin/env python3
"""Specification linter for the Agentic CMMS repository (make spec-lint / make coverage).

Checks (errors fail the run):
  1. Stable-ID definitions are unique; every referenced ID resolves.
  2. Every REQ definition carries a [P0-P3|S0-S7|T/A/I/D] tag.
  3. Relative Markdown links resolve.
  4. YAML and JSON files parse; agent cards, scenarios, tools, and autonomy matrix are consistent.
  5. Slice coverage: every REQ tagged Sn is covered by a TASK in specs/Sn-*.md (explicit id or range).
Warnings: low verification coverage, unreferenced constitution rules, orphan SCN/ADR.
Usage: python tools/spec_lint.py [--coverage] [--bundle] [--strict]
"""
import re, sys, json, pathlib, collections
try:
    import yaml
except ImportError:
    print("pyyaml is required: pip install pyyaml"); sys.exit(2)

ROOT = pathlib.Path(__file__).resolve().parent.parent
ID_PAT = (r"(?:CON-\d{3}|REQ-[A-Z0-9]+-\d{3}|ADR-\d{4}|SCN-\d{3}|AGT-\d{2}|TOOL-[A-Z]+-\d{2}|"
          r"EVT-[A-Z]+-\d{2}|SET-[A-Z0-9]+-\d{3}|SCR-[A-Z]+-\d{3}|RISK-\d{2}|OQ-\d{2}|TASK-S\d-\d{3})")
ID_RE = re.compile(r"(?<![A-Za-z0-9-])" + ID_PAT + r"(?![A-Za-z0-9])")
RANGE_RE = re.compile(r"(REQ-[A-Z0-9]+-)(\d{3})\.\.(\d{3})")
DEF_MD_RE = re.compile(r"^(?:- \*\*(" + ID_PAT + r")\*\*|#{1,3} (" + ID_PAT + r")\b)")
DEF_YAML_RE = re.compile(r"""\bid:\s*["']?(""" + ID_PAT + r""")["']?""")
REQ_TAG_RE = re.compile(r"\*\*(REQ-[A-Z0-9]+-\d{3})\*\*\s+\[(P[0-3])\|(S[0-7])\|([TAID])\]")
TEXT_EXT = {".md", ".yaml", ".yml", ".json", ".sql", ".py", ".conf", ".txt"}
SKIP_DIRS = {".git", "node_modules", "_bundle"}

errors, warnings = [], []
def err(msg): errors.append(msg)
def warn(msg): warnings.append(msg)

def files(exts=TEXT_EXT):
    for p in sorted(ROOT.rglob("*")):
        if p.is_file() and p.suffix in exts and not (set(p.relative_to(ROOT).parts) & SKIP_DIRS):
            yield p

def rel(p): return str(p.relative_to(ROOT))


def _lum(h):
    h = h.lstrip("#")
    r, g, b = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)

def _contrast(a, b):
    la, lb = _lum(a), _lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)

def check_ui():
    """UI consistency (REQ-UXD-801, REQ-UXD-802): prototype vs UX-01 and token contrast."""
    ux = (ROOT / "docs/ux/UX-01-information-architecture.md").read_text(encoding="utf-8")
    sec = ux.split("## 2. Icon rail")[1].split("## 3.")[0]
    modules = []
    for line in sec.splitlines():
        if line.startswith("|") and not line.startswith("|---") and not line.startswith("| Icon"):
            cells = [c.strip() for c in line.strip("|").split("|")]
            modules.append(cells[1])
    proto = (ROOT / "design/prototype/desktop-workspace.html").read_text(encoding="utf-8")
    for m in modules:
        if f'aria-label="{m}"' not in proto:
            err(f"design/prototype/desktop-workspace.html: rail module missing: {m}")
    for needle in ("Site:", "OT read-only", "Budget", "Role:", "Delegation:", 'aria-label="Notifications"', 'aria-label="Profile"',
                   "UNS broker", "Edge gateway", "Last sync", "Autonomy matrix", "Evals", "Alert budget", "Build",
                   "never write to it", 'aria-label="Agent chat"'):
        if needle not in proto:
            err(f"design/prototype/desktop-workspace.html: required shell item missing: {needle}")
    retired_mobile = ROOT / "design/prototype/mobile-technician-ar.html"
    if retired_mobile.exists():
        err("design/prototype/mobile-technician-ar.html: native/mobile prototype must not be shipped in the browser-only product")
    tk = json.loads((ROOT / "packages/design-tokens/tokens.json").read_text(encoding="utf-8"))
    palette = {v.lower() for grp in tk["color"].values() for v in grp.values()} | {"#fff", "#ffffff"}
    for f in ("design/prototype/desktop-workspace.html",):
        for h in set(re.findall(r"#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b", (ROOT / f).read_text(encoding="utf-8"))):
            if h.lower() not in palette:
                err(f"{f}: color {h} is not a design token")
    for pr in tk["contrast_pairs"]:
        grp = tk["color"][pr["theme"]]
        ratio = _contrast(grp[pr["fg"]], grp[pr["bg"]])
        passes = ratio >= pr["min"]
        if passes != pr["expected_pass"]:
            err(f"tokens: contrast {pr['theme']} {pr['fg']} on {pr['bg']} = {ratio:.2f} (min {pr['min']}) differs from expected_pass={pr['expected_pass']}")
    return len(modules)

def main():
    coverage = "--coverage" in sys.argv
    strict = "--strict" in sys.argv
    if "--bundle" in sys.argv:
        return bundle()
    defs = collections.defaultdict(list)      # id -> [file]
    req_tags = {}                              # req -> (prio, slice, method)
    texts = {}
    for p in files():
        t = p.read_text(encoding="utf-8")
        texts[p] = t
        if p.suffix == ".md":
            for i, line in enumerate(t.splitlines(), 1):
                m = DEF_MD_RE.match(line)
                if m:
                    ident = m.group(1) or m.group(2)
                    defs[ident].append(f"{rel(p)}:{i}")
        elif p.suffix in {".yaml", ".yml"}:
            for m in DEF_YAML_RE.finditer(t):
                defs[m.group(1)].append(rel(p))
        for m in REQ_TAG_RE.finditer(t):
            req_tags[m.group(1)] = (m.group(2), m.group(3), m.group(4))
    # ADR files define their ADR id by filename heading
    for p in (ROOT / "docs" / "adr").glob("ADR-*.md"):
        m = re.match(r"(ADR-\d{4})", p.name)
        if m and m.group(1) not in defs:
            defs[m.group(1)].append(rel(p))
        txt = texts[p]
        for sec in ("Status", "Context", "Decision", "Consequences"):
            if not re.search(rf"^##\s+{sec}\b", txt, re.M):
                err(f"{rel(p)}: missing section '{sec}'")
    # 1. duplicates
    for ident, locs in defs.items():
        if len(locs) > 1:
            err(f"duplicate definition {ident}: {', '.join(locs)}")
    # 2. REQ tags
    for ident in [i for i in defs if i.startswith("REQ-")]:
        if ident not in req_tags:
            err(f"{ident} ({defs[ident][0]}): missing [P|S|V] tag")
    # references
    allowed_prefix_skip = ("REQ-XXX", "REQ-MOD", "REQ-AGT-*")
    for p, t in texts.items():
        if p.name == "spec_lint.py":
            continue
        scan = re.sub(RANGE_RE, lambda m: m.group(1) + m.group(2) + " " + m.group(1) + m.group(3), t)
        for m in ID_RE.finditer(scan):
            ident = m.group(0)
            if ident not in defs:
                err(f"{rel(p)}: unresolved reference {ident}")
    # 3. markdown links
    link_re = re.compile(r"\[[^\]]*\]\(([^)#\s]+)(?:#[^)]*)?\)")
    for p, t in texts.items():
        if p.suffix != ".md":
            continue
        for m in link_re.finditer(t):
            target = m.group(1)
            if re.match(r"^[a-z]+://|^mailto:", target):
                continue
            if not (p.parent / target).resolve().exists():
                err(f"{rel(p)}: broken link {target}")
    # 4. parse YAML/JSON
    parsed = {}
    for p in files({".yaml", ".yml", ".json"}):
        try:
            parsed[p] = yaml.safe_load(texts[p]) if p.suffix != ".json" else json.loads(texts[p])
        except Exception as e:
            err(f"{rel(p)}: parse error: {e}")
    # agent cards
    schema_path = ROOT / "contracts/jsonschema/agent-card.schema.json"
    schema = json.loads(schema_path.read_text())
    try:
        import jsonschema
        validator = jsonschema.Draft202012Validator(schema)
    except Exception:
        validator = None
    tool_ids, tool_risk = set(), {}
    tools_doc = parsed.get(ROOT / "contracts/mcp/tools.yaml") or {}
    for t in tools_doc.get("tools", []):
        tool_ids.add(t["id"]); tool_risk[t["id"]] = t["risk_class"]
        if t["risk_class"] not in {"R0", "R1", "R2", "R3"}:
            err(f"tools.yaml {t['id']}: invalid risk class {t['risk_class']}")
    matrix = parsed.get(ROOT / "agents/autonomy-matrix.yaml") or {}
    ceilings = matrix.get("agent_ceilings", {})
    order = {"L0": 0, "L1": 1, "L2": 2, "L3": 3, "L4": 4}
    card_ids = set()
    for p, d in parsed.items():
        if p.parent == ROOT / "agents/cards":
            card_ids.add(d["id"])
            if validator:
                for e in validator.iter_errors(d):
                    err(f"{rel(p)}: schema: {e.message}")
            else:
                for k in schema["required"]:
                    if k not in d: err(f"{rel(p)}: missing key {k}")
            for tid in d.get("tools", []):
                if tid not in tool_ids: err(f"{rel(p)}: unknown tool {tid}")
                elif tool_risk[tid] == "R3" and order[d["max_autonomy"]["ceiling"]] > 2:
                    err(f"{rel(p)}: R3 tool {tid} with ceiling above L2")
            if d["id"] not in ceilings:
                err(f"autonomy-matrix: no ceiling for {d['id']}")
            elif ceilings[d["id"]] != d["max_autonomy"]["ceiling"]:
                err(f"{rel(p)}: ceiling {d['max_autonomy']['ceiling']} != matrix {ceilings[d['id']]}")
    for a in ceilings:
        if a not in card_ids: err(f"autonomy-matrix: ceiling for unknown agent {a}")
    # scenarios
    scn_verifies = collections.defaultdict(list)
    for p, d in parsed.items():
        if p.parent == ROOT / "evals/scenarios":
            for s in d.get("scenarios", []):
                for k in ("id", "title", "verifies", "given", "must", "must_not", "slice"):
                    if k not in s: err(f"{rel(p)} {s.get('id','?')}: missing {k}")
                for r in s.get("verifies", []):
                    scn_verifies[r].append(s["id"])
                for a in s.get("agents", []):
                    if a not in card_ids: err(f"{rel(p)} {s['id']}: unknown agent {a}")
    # card evals must exist (covered by unresolved references) and be linked both ways (warning)
    # 5. slice coverage by tasks
    task_cov = collections.defaultdict(set)    # slice -> set(req)
    task_ids = collections.defaultdict(list)
    for p, t in texts.items():
        if p.parent == ROOT / "specs" and p.suffix == ".md":
            m = re.match(r"(S[0-7])-", p.name)
            if not m: continue
            sl = m.group(1)
            for tm in re.finditer(r"^- \*\*(TASK-S\d-\d{3})\*\*", t, re.M):
                task_ids[sl].append(tm.group(1))
            for rm in RANGE_RE.finditer(t):
                pre, a, b = rm.group(1), int(rm.group(2)), int(rm.group(3))
                for n in range(a, b + 1):
                    task_cov[sl].add(f"{pre}{n:03d}")
            for im in ID_RE.finditer(t):
                if im.group(0).startswith("REQ-"):
                    task_cov[sl].add(im.group(0))
    uncovered = collections.defaultdict(list)
    for r, (pr, sl, vm) in req_tags.items():
        if r not in task_cov[sl]:
            uncovered[sl].append(r)
    for sl, rs in sorted(uncovered.items()):
        err(f"slice {sl}: {len(rs)} requirement(s) without a task: {', '.join(sorted(rs)[:12])}{' ...' if len(rs) > 12 else ''}")
    n_modules = check_ui()
    # modules and constitution usage
    mods = collections.Counter(i.split("-")[1] for i in defs if i.startswith("REQ-"))
    cons_defs = [i for i in defs if i.startswith("CON-")]
    for c in cons_defs:
        used = any(c in t for p, t in texts.items() if rel(p) != "docs/02-constitution.md")
        if not used: warn(f"constitution rule {c} is not referenced outside the constitution")
    # verification coverage
    p01 = [r for r, (pr, sl, vm) in req_tags.items() if pr in ("P0", "P1")]
    verified = [r for r in p01 if r in scn_verifies]
    # report
    if coverage:
        print("== Requirements by module ==")
        for k, v in sorted(mods.items()): print(f"  {k:5s} {v}")
        print(f"  TOTAL {sum(mods.values())}")
        print("== Requirements by slice ==")
        by_slice = collections.Counter(sl for _, sl, _ in req_tags.values())
        for k in sorted(by_slice): print(f"  {k}: {by_slice[k]} (tasks: {len(task_ids[k])})")
        print(f"== UI: {n_modules} rail modules verified against the prototype; token contrast pairs recomputed")
        print("== Priority ==", dict(collections.Counter(pr for pr, _, _ in req_tags.values())))
        print(f"== Scenario verification of P0/P1: {len(verified)}/{len(p01)} ({100*len(verified)//max(1,len(p01))}%)")
        print(f"== Definitions: CON {len(cons_defs)}, ADR {sum(1 for i in defs if i.startswith('ADR-'))}, SCN {sum(1 for i in defs if i.startswith('SCN-'))}, "
              f"AGT {sum(1 for i in defs if i.startswith('AGT-'))}, TOOL {sum(1 for i in defs if i.startswith('TOOL-'))}, "
              f"EVT {sum(1 for i in defs if i.startswith('EVT-'))}, SET {sum(1 for i in defs if i.startswith('SET-'))}, "
              f"SCR {sum(1 for i in defs if i.startswith('SCR-'))}, RISK {sum(1 for i in defs if i.startswith('RISK-'))}, TASK {sum(1 for i in defs if i.startswith('TASK-'))}")
    else:
        warn(f"scenario verification of P0/P1 requirements: {len(verified)}/{len(p01)} (informational; targets rise by slice)")
    for w in warnings: print("WARN ", w)
    for e in errors: print("ERROR", e)
    print(f"spec-lint: {len(errors)} error(s), {len(warnings)} warning(s)")
    return 1 if errors or (strict and warnings) else 0

def bundle():
    order = ["README.md", "docs/00-index.md", "docs/01-vision-scope.md", "docs/02-constitution.md", "docs/03-glossary.md", "docs/04-standards-and-references.md"]
    for d in ("docs/architecture", "docs/domain", "docs/ux", "docs/adr", "specs"):
        order += [rel(p) for p in sorted((ROOT / d).glob("*.md"))]
    out = ROOT / "docs" / "_bundle"
    out.mkdir(exist_ok=True)
    parts = [(ROOT / f).read_text(encoding="utf-8") for f in order if (ROOT / f).exists()]
    (out / "agentic-cmms-spec.md").write_text("\n\n---\n\n".join(parts), encoding="utf-8")
    print(f"bundle written: docs/_bundle/agentic-cmms-spec.md ({len(parts)} documents)")
    return 0

if __name__ == "__main__":
    sys.exit(main())
