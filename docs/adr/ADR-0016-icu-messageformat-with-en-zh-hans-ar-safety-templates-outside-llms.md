# ADR-0016: ICU MessageFormat with en, zh-Hans, ar; safety templates outside LLMs

## Status
Accepted

## Context
Three languages with RTL and CJK require systematic tooling and a hard line on safety text.

## Decision
ICU catalogs, CLDR data, logical CSS, bidi isolation, per-language glossaries, approved safety templates with hash verification, CI checks for missing keys.

## Consequences
Translation workflow and native review are part of delivery; adds test matrix.

## Alternatives considered
Ad-hoc string tables (drift); machine translation for safety text (unacceptable).

## Links
CON-030, CON-060, REQ-I18-001
