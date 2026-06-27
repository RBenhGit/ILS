# FMEA in Radiotherapy (Failure Mode and Effects Analysis)

**Type:** Topic
**Status:** developing
**Last updated:** 2026-06-27
**Sources:** [fmea-radiotherapy]

## Summary

Failure Mode and Effects Analysis (FMEA) is a proactive risk assessment tool adapted from aerospace and nuclear industries for radiotherapy quality management. In RT, FMEA maps each step of the treatment workflow (91 steps for EBRT, 88 for brachytherapy), identifies potential failure modes, and scores each on Probability (P), Severity (S), and Detectability (D) to compute a Risk Priority Number (RPN = P×S×D). AAPM TG-100 (2016) formalized the FMEA approach for RT, providing a companion process map and risk matrices.

## Key Facts / Claims

- FMEA is defined in TG-100 as one of three core proactive QA tools alongside fault trees and process mapping [fmea-radiotherapy]
- RT FMEA uses a 1–10 scale for each of P, S, D; RPN range 1–1000 [fmea-radiotherapy]
- **Treatment planning and pretreatment verification are consistently the highest-RPN phases** across published FMEA studies [fmea-radiotherapy]
- FMEA findings are validated by RO-ILS data: the same workflow steps dominate both proactive (FMEA) and reactive (ILS) analyses [fmea-radiotherapy]
- SBRT and HDR brachytherapy consistently score higher RPNs than conventional EBRT due to tight coupling and high dose-per-fraction [fmea-radiotherapy]
- FMEA is most powerful as a team exercise — the discussion generates systemic awareness beyond the final RPN table [fmea-radiotherapy]

## Connections

- [[ro-ils]] — RO-ILS incident data validates and calibrates FMEA occurrence scores
- [[tg100-aapm]] — TG-100 is the primary FMEA guidance document for RT
- [[human-factors-rt-safety]] — HFACS confirms the same high-risk stages as FMEA
- [[ils-scoring-system]] — ILS severity scoring addresses the same risk dimensions as FMEA severity scale

## Open Questions

- How should FMEA RPNs be updated in response to ILS findings?
- Is there a standardized process for inter-departmental FMEA benchmarking?

## Raw Notes

- TG-100 (Ford et al. 2012): https://aapm.onlinelibrary.wiley.com/doi/10.1118/1.4906577
- See also QualityRT wiki: https://github.com/RBenhGit/QualityRT
