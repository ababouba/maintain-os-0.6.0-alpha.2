# Design tokens

`tokens.json` is the single source of design tokens (REQ-UXD-501, slice S0). The build step (TASK-S0-010) generates CSS variables, a Tailwind theme, and native tokens from it. `contrast_pairs` lists the foreground/background pairs the project relies on; `tools/spec_lint.py` recomputes WCAG contrast ratios and fails when a pair marked `expected_pass: true` is below its minimum, or when a pair marked `expected_pass: false` unexpectedly passes (so documented exclusions stay honest, for example white text on the coral accent).

Rules (see `docs/ux/UX-05-design-system.md`): coral never carries small text; primary buttons are carbon with paper text; Arabic and Chinese use zero letter-spacing.
