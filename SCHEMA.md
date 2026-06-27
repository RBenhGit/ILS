# ILS Wiki Schema

Governance rules for the ContextSpace wiki embedded in this repository.

## Wiki Location

`wiki/topics/` — one Markdown file per topic, entity, or synthesis.

## Page Template

```markdown
# <Title>

**Type:** Topic | Entity | Synthesis
**Status:** stub | developing | mature
**Last updated:** YYYY-MM-DD
**Sources:** [source-slug], [source-slug-2]

## Summary
One paragraph. The most important thing to know about this topic.

## Key Facts / Claims
- Bullet list of citable facts. Every bullet must end with its source citation, e.g. [source-slug]

## Connections
- [[related-topic-slug]] — one sentence on how they relate

## Open Questions
- Questions the source leaves unanswered

## Raw Notes
Overflow space for URLs and unprocessed notes.
```

## Naming Rules

- Slugs: lowercase, hyphen-separated (`incident-learning-systems-international.md`)
- Cross-repo links to QualityRT: plain URLs in `## Raw Notes`, not `[[wiki-link]]` syntax
- System names: **RO-ILS**, **SAFRON**, **ROSIS/ROSEIS**, **NSIR-RT** — no shorthand

## Agent Rules

**Ingest:** Process unlogged files from `raw/`. Identify topics and claims. Create/update pages with citations. Append entries to `wiki/log.md`.

**Query:** Load relevant pages from `wiki/index.md`. Synthesize answers with inline citations. Optionally save novel findings as synthesis pages.

**Lint:** Scan for contradictions, orphan pages, missing links, stale stubs. Report findings without auto-fixing.

## Strict Guardrails

- Never modify files in `raw/`
- Never delete wiki pages
- Never invent facts not present in a cited source
- Never remove `[[link]]` references without confirming the target is truly unreachable
- Never cite dosimetric severity values or RPN scores without a source slug

## ILS Domain Standards

- **Causal taxonomy**: 6 categories only (Ford 2012 consensus) — organizational management, technical, human behavior, patient-related, external factors, procedural
- **Severity scale**: 0–10 medical + dosimetric deviation scale (AAPM 2012 consensus)
- **Process map**: 91 steps EBRT, 88 steps brachytherapy, 35/32 safety barriers
