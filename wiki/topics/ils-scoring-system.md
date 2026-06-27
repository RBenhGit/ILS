# ILS Severity Scoring System

**Type:** Topic
**Status:** mature
**Last updated:** 2026-06-27
**Sources:** [beilinson-ils-spec-docx]

## Summary

The ILS severity scoring system quantifies the seriousness of a radiotherapy incident across 6 independent dimensions, producing a report severity score (0–14) and an overall severity score (0–24) when combined with dosimetric deviation. The system is implemented in `app/scoring.py` and is calculated automatically on both Form 1 submission (partial) and Form 2 completion (full). Score weights are fixed per the original specification and must not be changed without explicit authorization.

## Scoring Dimensions

### Dimension 1: Stage (שלב בו האירוע קרה)

| Value | Score |
|---|---|
| קבלה | 0 |
| סימולציה | 0 |
| סימון | 0 |
| מרשם | 0 |
| תכנון | 0 |
| בקרת איכות | 0 |
| **לפני טיפול** | **1** |
| מהלך הטיפול | 0 |
| מעקב | 0 |
| אחר | 0 |

Only "לפני טיפול" scores non-zero — incidents identified immediately before treatment start carry heightened risk. [beilinson-ils-spec-docx]

### Dimension 2: Type (סוג הפגיעה)

| Value | Score |
|---|---|
| מנהלי | 1 |
| מקרה בטיחות | 1 |
| כמעט נפגע | 2 |
| **נפגע** | **3** |

Reflects AHRQ incident classification: incidents (reached patient) score highest. [beilinson-ils-spec-docx]

### Dimension 3: Nature (אופי הפגיעה)

| Value | Score |
|---|---|
| ללא נפגעים | 0 |
| נפגע יחיד | 1 |
| **נפגעים מרובים** | **3** |

[beilinson-ils-spec-docx]

### Dimension 4: Frequency (תדירות הפגיעה)

| Value | Score |
|---|---|
| אירוע חד פעמי | 0 |
| **אירוע חוזר** | **2** |

[beilinson-ils-spec-docx]

### Dimension 5: Supporting Parameters (פרמטרים תומכים)

| Count | Score |
|---|---|
| None / empty | 0 |
| One selected | 1 |
| Two or more | 2 |

Supporting parameters are mutually exclusive from the primary cause — the primary cause option is hidden from the supporting params checkboxes dynamically. [beilinson-ils-spec-docx]

### Dimension 6: QI Conclusion (מסקנות QI)

| Value | Score |
|---|---|
| ללא שינוי | 0 |
| חידוד נוהל קיים | 1 |
| שינוי נוהל קיים | 2 |
| נוהל חדש | 2 |
| **המשך חקירת אירוע** | **3** |

Filled only in Form 2 (QI committee). [beilinson-ils-spec-docx]

### Dosimetric Severity (חומרה דוזימטרית)

| Value | Score |
|---|---|
| לא רלוונטי | 0 |
| קטן מ-5% | 1 |
| 5%–10% | 4 |
| 10%–25% | 6 |
| 25%–100% | 8 |
| גדול מ-100% | 10 |

Non-linear scale reflects clinical dose-deviation thresholds. Filled only in Form 2. [beilinson-ils-spec-docx]

## Formulas

```
report_severity = score_stage + score_type + score_nature + score_frequency + score_params + score_qi_conclusion
overall_severity = report_severity + dosimetric_severity
```

**Range**: report_severity 0–14 | overall_severity 0–24

## Severity Thresholds (Dashboard Display)

| overall_severity | Display |
|---|---|
| ≥ 8 | אדום (table-danger) |
| ≥ 5 | צהוב (table-warning) |
| < 5 | ירוק (default) |

## Implementation Notes

- `scoring.calculate(incident_dict)` is a pure function — takes the incident dict, returns a dict of all 8 score fields
- Called twice: on Form 1 POST (QI fields absent → qi_conclusion=0, dosimetric=0) and on Form 2 POST (full recalculation)
- The merged dict `{**incident, **updates}` is passed to ensure Form 1 fields are retained during Form 2 scoring
- Never call raw SQL for scoring — always use `scoring.calculate()` then pass result to `db.update_incident()`

## Connections

- [[beilinson-rt-ils]] — this scoring system is embedded in the Beilinson ILS application
- [[ro-ils]] — RO-ILS uses similar (though distinct) NMRI severity scoring; comparison shows this system is locally calibrated
- [[fmea-radiotherapy]] — the severity dimension maps to FMEA "S" (Severity) score; stage dimension maps to process step risk
- [[tg100-aapm]] — TG-100's severity scale and process taxonomy informed the scoring design
- [[human-factors-rt-safety]] — frequency dimension (חוזר/חד פעמי) aligns with human factors recurrence analysis

## Open Questions

- Should the score thresholds (≥8 red, ≥5 yellow) be validated against historical Beilinson incident outcomes?
- Is the non-linear dosimetric scale (0,1,4,6,8,10) calibrated to any published dose-deviation severity framework?

## Raw Notes

- Implemented in: `app/scoring.py`
- Source: `docs/אפיון דיווח למידה אירוע חריג רדיותרפיה.docx`
- **Score weights are fixed** — do not modify without explicit authorization from the ILS committee
