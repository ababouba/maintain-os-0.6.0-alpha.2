# UX-05 — Design System (Tokens, Typography, Components, Accessibility)

**Direction:** "calm industrial intelligence": mostly black, white, and zinc surfaces with generous space and hairline dividers; one accent used sparingly as functional punctuation; pill-shaped actions; a floating dark pill for primary navigation chrome. Derived from the supplied Superpower style reference and adapted for dense, accessible, multilingual operational software.

## 1. Color tokens
| Token | Value | Use |
|---|---|---|
| `--color-carbon` | `#18181b` | Primary text, primary buttons, dark chrome |
| `--color-ink` | `#000000` | Wordmark, strongest borders |
| `--color-zinc` | `#71717a` | Secondary text on white only (4.8:1) |
| `--color-zinc-strong` | `#52525b` | Secondary text on fog and in dense UI |
| `--color-ash` | `#a1a1aa` | Disabled, tertiary, inactive borders |
| `--color-mist` | `#e4e4e7` | Hairlines, card borders, dividers |
| `--color-fog` | `#f4f4f5` | Muted surface, app background behind cards |
| `--color-paper` | `#ffffff` | Page and card surface |
| `--color-coral` | `#fc5f2b` | Accent: brand mark, agent indicator, severity fills, confidence bars, active markers |
| `--color-coral-glow` | `#ff8b64` | Decorative gradient endpoint only |
| `--color-chrome-text` | `#d4d4d8` | Text and icons on dark chrome (top bar, dock header) |
| `--color-chrome-surface` | `#27272a` | Input and control surface on dark chrome |
| `--color-chrome-border` | `#3f3f46` | Borders on dark chrome |
Measured contrast (recomputed by `tools/spec_lint.py` from `packages/design-tokens/tokens.json`): carbon on paper 17.7:1; zinc on paper 4.83:1; zinc-strong on fog 7.0:1; zinc on fog 4.4:1 (below 4.5, so not used for small text on fog); paper on coral 3.08:1 (insufficient for text, hence carbon primary buttons); carbon on coral 5.75:1.

Rules: coral never carries small text and never alone conveys meaning; **primary buttons are carbon with white text** (white on coral does not reach 4.5:1); keep the palette dichromatic (neutrals + coral); status uses shape and label plus coral intensity.

### Severity and state semantics (not color alone)
Critical: filled coral dot + label "Critical". Warning/watch: coral outline dot + label. Normal: hollow zinc dot. Offline/stale: dashed outline + label. Agent-origin: small coral spark glyph + "Agent". Autonomy badges: text `L1..L4` with agent name.

### Dark theme
Surfaces `#09090b` (canvas), `#18181b` (cards), borders `#27272a`, text `#fafafa`, secondary `#a1a1aa`; coral unchanged. Contrast verified by automated tests.

## 2. Typography
- Latin: **Inter Tight** (substitute for the reference's proprietary geometric sans), weights 400 and 700 only; display headlines at weight 400 with tight negative tracking.
- Mono: **JetBrains Mono** for tags, IDs, units, metadata, timestamps.
- Arabic: **IBM Plex Sans Arabic** (or Noto Sans Arabic); **no negative letter-spacing**; line-height +0.1.
- Chinese: **Noto Sans SC** with system fallbacks; line-height 1.5-1.6; no letter-spacing.
- Fonts are open-licensed (OFL); verify and bundle with license files.

Scale (px / line-height / tracking): caption 11/1.5/-0.005em; body 15/1.5/-0.005em; body-lg 17/1.4/-0.009em; subheading 19/1.4/-0.009em; heading-sm 22/1.25/-0.012em; heading 30/1.2/-0.013em; heading-lg 45/1.13/-0.015em; display 66/1.0/-0.025em. In dense data views use 13-14 px body.

## 3. Spacing, shape, elevation, layout
Base unit 4 px; scale 4, 8, 11, 16, 19, 24, 28, 60. Radius: cards 15, nav/dock 15, small cards 5, icons 7.5, pills and buttons 9999. Elevation: one hairline shadow `0 2px 2px rgba(0,0,0,.05)`; surfaces are flat otherwise. Layout: content max width 1200 px for reading pages; app shell is full-bleed with 10 px gutters; section gap 75 px on marketing/overview pages, 16-24 px in dense workspaces.

## 4. Components (registry names)
Shell: TopBar, IconRail, WorkspaceTabs, StatusBar, AgentDock. Data: DataTable (virtualized, column chooser, saved views), KanbanBoard, GanttBoard, TreeView, Timeline, KpiCard, HealthBadge, SeverityDot, ConfidenceBar, SparkLine, TimeSeriesChart, SpectrumChart, HeatMap, FloorPlan, FlowDiagram. Forms: Field, UnitInput, TagInput, ScanInput, VoiceInput, SignaturePad, Checklist. Agent: ProposalCard, EvidenceDrawer, DiffCard, WorkOrderDraftCard, ScheduleDiffCard, PartsAvailabilityCard, ComparisonTable, SignalChartCard, CitationChip, TraceDisclosure, AutonomyBadge, DelegationChip, ContextChip. Feedback: Toast, Banner, InlineAlert, ConfirmDialog. Buttons: pill primary (carbon), pill secondary (outline mist), ghost, destructive (carbon with confirm), icon button (44 px minimum).

## 5. Interaction principles
Calm by default (no animation noise), purposeful motion under 200 ms, reduced-motion respected; focus rings visible (2 px carbon with 2 px paper offset); keyboard parity; undo where possible; destructive actions confirm with diff; empty states instruct; skeleton loading; optimistic UI only for idempotent, reversible actions.

## 6. Accessibility (WCAG 2.2 AA)
Contrast 4.5:1 text, 3:1 UI components; target size at least 24 px (44 px on touch/mobile, 48 dp glove mode); focus not obscured; consistent help; accessible authentication; screen reader names for icons and charts (data tables as alternatives); no color-only meaning; live regions for streaming agent output with polite announcements; captions/transcripts for audio features.

## 7. Requirements
- **REQ-UXD-501** [P1|S0|T] Design tokens shall live in one source (JSON) generating versioned CSS variables and browser theme tokens; native platform token outputs are not part of the current browser-only product build.
- **REQ-UXD-502** [P1|S1|T] Automated contrast tests shall verify all token pairs in light and dark themes.
- **REQ-UXD-503** [P1|S1|T] Component library shall have Storybook-style documentation, accessibility tests, and RTL/LTR visual snapshots.
- **REQ-UXD-504** [P1|S1|T] Primary actions use the carbon pill; coral is reserved per the rules above; lint rules or tests flag violations in components.
- **REQ-UXD-505** [P2|S1|T] Density modes (comfortable, compact), light/dark/high-contrast themes, and reduced motion are supported.
- **REQ-UXD-506** [P1|S3|T] Streaming agent output shall be announced via polite live regions and never steal focus.
