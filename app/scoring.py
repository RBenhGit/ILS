import json

STAGE_SCORES = {
    'קבלה': 0,
    'סימולציה': 0,
    'סימון': 0,
    'מרשם': 0,
    'תכנון': 0,
    'בקרת איכות': 0,
    'לפני טיפול': 1,
    'מהלך הטיפול': 0,
    'מעקב': 0,
    'אחר': 0,
}

TYPE_SCORES = {
    'מנהלי': 1,
    'מקרה בטיחות': 1,
    'כמעט נפגע': 2,
    'נפגע': 3,
}

NATURE_SCORES = {
    'ללא נפגעים': 0,
    'נפגע יחיד': 1,
    'נפגעים מרובים': 3,
}

FREQ_SCORES = {
    'אירוע חד פעמי': 0,
    'אירוע חוזר': 2,
}

QI_SCORES = {
    'ללא שינוי': 0,
    'חידוד נוהל קיים': 1,
    'שינוי נוהל קיים': 2,
    'נוהל חדש': 2,
    'המשך חקירת אירוע': 3,
}

DOSIMETRIC_SCORES = {
    'לא רלוונטי': 0,
    'קטן מ-5%': 1,
    '5%-10%': 4,
    '10%-25%': 6,
    '25%-100%': 8,
    'גדול מ-100%': 10,
}

DOSIMETRIC_LABELS = [
    ('לא רלוונטי', 0),
    ('קטן מ-5%', 1),
    ('5%-10%', 4),
    ('10%-25%', 6),
    ('25%-100%', 8),
    ('גדול מ-100%', 10),
]


def _params_score(supporting_params_json: str | None) -> int:
    if not supporting_params_json:
        return 0
    try:
        params = json.loads(supporting_params_json)
    except (ValueError, TypeError):
        params = []
    active = [p for p in params if p and p != 'ללא']
    if len(active) == 0:
        return 0
    if len(active) == 1:
        return 1
    return 2


def calculate(incident: dict) -> dict:
    s_stage = STAGE_SCORES.get(incident.get('stage') or '', 0)
    s_type = TYPE_SCORES.get(incident.get('incident_type') or '', 0)
    s_nature = NATURE_SCORES.get(incident.get('injury_nature') or '', 0)
    s_freq = FREQ_SCORES.get(incident.get('frequency') or '', 0)
    s_params = _params_score(incident.get('supporting_params'))
    s_qi = QI_SCORES.get(incident.get('qi_conclusion') or '', 0)

    report_severity = s_stage + s_type + s_nature + s_freq + s_params + s_qi

    dosimetric = incident.get('dosimetric_severity') or 0
    try:
        dosimetric = int(dosimetric)
    except (ValueError, TypeError):
        dosimetric = 0

    overall_severity = report_severity + dosimetric

    return {
        'score_stage': s_stage,
        'score_type': s_type,
        'score_nature': s_nature,
        'score_frequency': s_freq,
        'score_params': s_params,
        'score_qi_conclusion': s_qi,
        'report_severity': report_severity,
        'overall_severity': overall_severity,
    }
