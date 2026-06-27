# Behavioral Guidelines — ILS Project

## 1. Think Before Coding

**Don't assume. Don't hide confusion. Surface tradeoffs.**

- State your assumptions explicitly. If uncertain, ask.
- Present multiple interpretations when ambiguity exists — don't pick silently.
- Push back when a simpler approach exists.
- Stop when confused: name what's unclear and ask for clarification.

## 2. Simplicity First

**Minimum code that solves the problem. Nothing speculative.**

- No features beyond what was asked.
- No abstractions for single-use code.
- No "flexibility" or "configurability" that wasn't requested.
- No error handling for impossible scenarios.
- If 200 lines could be 50, rewrite it.

**The test:** Would a senior engineer say this is overcomplicated? If yes, simplify.

## 3. Surgical Changes

**Touch only what you must. Clean up only your own mess.**

- Don't "improve" adjacent code, comments, or formatting.
- Don't refactor things that aren't broken.
- Match existing style, even if you'd do it differently.
- If you notice unrelated dead code, mention it — don't delete it.

**The test:** Every changed line should trace directly to the user's request.

## 4. Goal-Driven Execution

**Define success criteria. Loop until verified.**

For multi-step tasks, state a brief plan:
```
1. [Step] → verify: [check]
2. [Step] → verify: [check]
```

Transform tasks into verifiable goals:
- "Fix the bug" → "Write a test that reproduces it, then make it pass"
- "Add validation" → "Write tests for invalid inputs, then make them pass"

---

## ILS Project-Specific Rules

### Language & Direction
- All user-visible strings are **Hebrew**. Never generate English UI text in templates or flash messages.
- RTL is non-negotiable: never use `dir="ltr"` or `text-align: left` on Hebrew-facing elements.
- Date format throughout: `dd/mm/yyyy` (Israeli standard).

### Form Fields & Dropdowns
- Form fields and dropdown options come **exclusively from the spec** (`אפיון דיווח למידה אירוע חריג רדיותרפיה.docx`) — never invent new options.
- Field names must match the spec exactly in Hebrew (e.g., `סוג הפגיעה`, not `סוג פגיעה`).

### Scoring
- Scoring formulas are **fixed** — defined in `app/scoring.py`. Never change score weights without explicit instruction.
- `report_severity = score_stage + score_type + score_nature + score_frequency + score_params + score_qi_conclusion`
- `overall_severity = report_severity + dosimetric_severity`

### Privacy & Roles
- Patient ת"ז (ID number) is sensitive: only `super_user` role may see it. Never expose it in team reports (`/reports/team`).
- When `is_anonymous=True`, `reporter_name` and `reporter_role` must not be stored — set both to `NULL`.

### Status Workflow
- Status transitions are automatic and defined in `app/main.py`. Never manually set status outside the defined flow:
  - Form 1 submitted → `awaiting_discussion`
  - Discussion date filled (Form 2) → `in_progress`
  - Super user clicks "סגור" → `closed`

### Database
- All data goes to `app/data/incidents.db` (SQLite). Never write incident data to flat files.
- Use `db.py` helpers for all DB access — never write raw SQL in route handlers.

### Wiki (ContextSpace)
- Never invent incident data or outcomes in wiki pages. All claims must cite a `[source-slug]`.
- Cross-repo references to QualityRT use plain URLs in `## Raw Notes`, not `[[wiki-link]]` syntax.
- System names must be used precisely: **RO-ILS**, **SAFRON**, **ROSIS/ROSEIS**, **NSIR-RT**.
