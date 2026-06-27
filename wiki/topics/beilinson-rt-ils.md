# Beilinson Radiotherapy ILS — Local System Description

**Type:** Entity
**Status:** developing
**Last updated:** 2026-06-27
**Sources:** [beilinson-incident-reporting-xlsx], [beilinson-ils-spec-docx]

## Summary

The Beilinson Radiotherapy Incident Learning System (ILS) is a local institutional implementation of incident learning for the Radiotherapy Unit at Rabin Medical Center, Beilinson Hospital (מרכז רפואי רבין — בית חולים בילינסון). It is a Flask/SQLite web application providing a two-form workflow: Form 1 (staff report, all personnel) and Form 2 (QI committee discussion, management only). The system is based on the RO-ILS/SAFRON model and adapted to local Hebrew-language, RTL workflow requirements.

## Key Facts / Claims

- **Working database**: 1,015 incidents recorded from October 2014 to present (as of project creation, June 2026) [beilinson-incident-reporting-xlsx]
- **Two-form workflow**: Form 1 (blue, staff) → Form 2 (green, QI committee) → closed [beilinson-ils-spec-docx]
- **Three user roles**: end_user (all staff), qi_user (QI managers), super_user (רן, ד"ר וייס, גרופי) [beilinson-ils-spec-docx]
- **Status workflow**: draft → awaiting_discussion → in_progress → closed [beilinson-ils-spec-docx]
- **QI committee meets every two weeks** to discuss accumulated incidents [beilinson-ils-spec-docx]
- **Severity scoring**: 6-dimension report severity + dosimetric severity = overall severity (0–10+ scale) [beilinson-ils-spec-docx]
- **Hebrew/RTL**: all UI in Hebrew, Bootstrap 5 RTL, `<html lang="he" dir="rtl">` [beilinson-ils-spec-docx]
- **Anonymous reporting option**: reporter name/role not stored when anonymous — privacy by design [beilinson-ils-spec-docx]
- Patient ת"ז (ID number) restricted to super_user role only — never appears in team reports [beilinson-ils-spec-docx]
- **Email notification**: sent to configured QI team when new incident is filed [beilinson-ils-spec-docx]
- Tech stack: Python 3, Flask 3.0+, SQLite, Bootstrap 5 RTL, no external auth library in v1 [beilinson-ils-spec-docx]

## Workflow Diagram

```
Staff submits Form 1
        ↓
status = awaiting_discussion
Email notification → QI team
        ↓
QI committee reviews (biweekly)
Fills Form 2 (discussion_date, conclusions, tasks)
        ↓
status = in_progress
        ↓
Super user closes: status = closed
```

## Severity Scoring Summary

| Dimension | Max Score | Trigger |
|---|---|---|
| Stage | 1 | לפני טיפול only |
| Type | 3 | נפגע |
| Nature | 3 | נפגעים מרובים |
| Frequency | 2 | אירוע חוזר |
| Params | 2 | 2+ supporting params |
| QI Conclusion | 3 | המשך חקירת אירוע |
| **Report Severity** | **14** | sum of above |
| Dosimetric | 10 | גדול מ-100% |
| **Overall Severity** | **24** | report + dosimetric |

## Connections

- [[ro-ils]] — the international model the Beilinson system is based on
- [[ils-scoring-system]] — detailed scoring formula documentation
- [[radiation-safety-culture-healthcare]] — safety culture foundation required for effective ILS
- [[human-factors-rt-safety]] — causal categories align with HFACS taxonomy
- [[incident-learning-systems-international]] — comparative context
- [[rt-patient-safety-context-map]] — systems view of how ILS fits into the broader RT safety landscape

## Open Questions

- What is the incident rate per patient treatment course at Beilinson compared to RO-ILS national data?
- What are the most common primary cause categories in the 1,015 historical incidents?
- How should historical Excel data be migrated into the new SQLite database?

## Raw Notes

- Source Excel: `docs/Incident reporting.xlsx` — 9 sheets, 1,015 incidents, Oct 2014–present
- Source spec: `docs/אפיון דיווח למידה אירוע חריג רדיותרפיה.docx`
- **Excel header discrepancy**: header row has phantom "מועד דיווח" column not in data rows — shifts columns from "שלב" onward. New system follows spec (DOCX), not Excel header.
- Organization: מרכז רפואי רבין, בית חולים בילינסון, יחידת קרינה
- Super users: רן, ד"ר וייס, גרופי
