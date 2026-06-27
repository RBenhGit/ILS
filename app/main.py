import csv
import io
import json
import os
import smtplib
from email.message import EmailMessage
from pathlib import Path

from dotenv import load_dotenv
from flask import (Flask, flash, redirect, render_template, request,
                   send_file, session, url_for)

import db
import scoring

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "dev-secret-change-in-prod")

UPLOAD_DIR = Path(__file__).parent / "data" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

QI_STAFF = [s.strip() for s in os.getenv("QI_STAFF", "").split(",") if s.strip()]
SUPER_USERS = [s.strip() for s in os.getenv("SUPER_USERS", "").split(",") if s.strip()]


# ── Jinja filter ─────────────────────────────────────────────────────────────

@app.template_filter("from_json")
def from_json_filter(value):
    if not value:
        return []
    try:
        return json.loads(value)
    except (ValueError, TypeError):
        return []


# ── Auth helpers ──────────────────────────────────────────────────────────────

def _get_role() -> str:
    return session.get("role", "end_user")


def _require_role(*roles):
    if _get_role() not in roles:
        flash("אין הרשאה לביצוע פעולה זו.", "danger")
        return redirect(url_for("new_report"))
    return None


# ── Email notification ────────────────────────────────────────────────────────

def _send_notification(incident_id: int, description: str):
    notify = os.getenv("NOTIFY_EMAILS", "")
    if not notify:
        return
    try:
        msg = EmailMessage()
        msg["Subject"] = f"[ILS בילינסון] דיווח חדש #{incident_id}"
        msg["From"] = os.getenv("SMTP_FROM", "ils@localhost")
        msg["To"] = notify
        msg.set_content(
            f"התקבל דיווח חדש במערכת ILS.\n\nמספר אירוע: {incident_id}\nתיאור: {description[:200]}\n\n"
            f"לצפייה: http://localhost:5000/report/{incident_id}/qi"
        )
        with smtplib.SMTP(os.getenv("SMTP_HOST", "localhost"),
                          int(os.getenv("SMTP_PORT", "25"))) as s:
            user = os.getenv("SMTP_USER")
            if user:
                s.starttls()
                s.login(user, os.getenv("SMTP_PASS", ""))
            s.send_message(msg)
    except Exception:
        pass  # notification failure must never break the form submit


# ── Role selection (dev convenience) ─────────────────────────────────────────

@app.route("/set-role/<role>")
def set_role(role: str):
    if role in ("end_user", "qi_user", "super_user"):
        session["role"] = role
    return redirect(url_for("dashboard"))


# ── Routes ────────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    return redirect(url_for("dashboard"))


@app.route("/report/new", methods=["GET", "POST"])
def new_report():
    if request.method == "GET":
        return render_template("form_staff.html")

    f = request.form
    is_anon = bool(f.get("is_anonymous"))

    params = request.form.getlist("supporting_params")
    params_json = json.dumps(params, ensure_ascii=False)

    data = {
        "patient_first_name": f.get("patient_first_name"),
        "patient_last_name": f.get("patient_last_name"),
        "patient_id": f.get("patient_id"),
        "treatment_organ": f.get("treatment_organ"),
        "reporter_name": None if is_anon else f.get("reporter_name"),
        "reporter_role": None if is_anon else f.get("reporter_role"),
        "is_anonymous": 1 if is_anon else 0,
        "description": f.get("description", "").strip()[:700],
        "improvement_notes": f.get("improvement_notes", "").strip()[:700],
        "stage": f.get("stage"),
        "stage_other_detail": f.get("stage_other_detail"),
        "incident_type": f.get("incident_type"),
        "injury_nature": f.get("injury_nature"),
        "frequency": f.get("frequency"),
        "recurrence_count": f.get("recurrence_count") or None,
        "recurrence_end_date": f.get("recurrence_end_date") or None,
        "incident_date": f.get("incident_date") or None,
        "incident_shift": f.get("incident_shift"),
        "incident_hour": f.get("incident_hour"),
        "primary_cause": f.get("primary_cause"),
        "primary_cause_other": f.get("primary_cause_other"),
        "supporting_params": params_json,
        "equipment_type": f.get("equipment_type"),
        "treatment_method": f.get("treatment_method"),
        "treatment_urgency": f.get("treatment_urgency"),
        "status": "awaiting_discussion",
    }

    # File attachment
    file = request.files.get("attachment")
    if file and file.filename:
        safe_name = f.get("description", "")[:20].replace(" ", "_") or "attachment"
        dest = UPLOAD_DIR / f"{safe_name}_{file.filename}"
        file.save(dest)
        data["attachment_path"] = str(dest)

    # Partial scoring at submit time (QI fields not yet filled)
    scores = scoring.calculate(data)
    data.update(scores)

    incident_id = db.create_incident(data)
    _send_notification(incident_id, data["description"])

    flash(f"הדיווח נשמר בהצלחה (מספר אירוע: {incident_id}).", "success")
    return redirect(url_for("dashboard"))


@app.route("/report/<int:incident_id>/qi", methods=["GET", "POST"])
def qi_form(incident_id: int):
    denied = _require_role("qi_user", "super_user")
    if denied:
        return denied

    incident = db.get_incident(incident_id)
    if not incident:
        flash("אירוע לא נמצא.", "danger")
        return redirect(url_for("dashboard"))

    tasks = db.get_tasks(incident_id)

    if request.method == "GET":
        return render_template(
            "form_qi.html",
            incident=incident,
            tasks=tasks,
            qi_staff=QI_STAFF,
            dosimetric_labels=scoring.DOSIMETRIC_LABELS,
        )

    f = request.form
    action = f.get("action", "save")

    participants = request.form.getlist("participants")
    dosimetric_raw = f.get("dosimetric_severity", "0")
    try:
        dosimetric_val = int(dosimetric_raw)
    except ValueError:
        dosimetric_val = 0

    updates = {
        "discussion_date": f.get("discussion_date") or None,
        "participants": json.dumps(participants, ensure_ascii=False),
        "qi_conclusion": f.get("qi_conclusion"),
        "qi_report_type": f.get("qi_report_type"),
        "qi_conclusion_detail": f.get("qi_conclusion_detail", "").strip()[:700],
        "dosimetric_severity": dosimetric_val,
        "case_summary": f.get("case_summary", "").strip()[:700],
        "category": f.get("category"),
        "ministry_report_required": 1 if f.get("ministry_report_required") else 0,
        "ministry_report_date": f.get("ministry_report_date") or None,
    }

    # Determine new status
    if action == "close" and _get_role() == "super_user":
        updates["status"] = "closed"
    elif f.get("discussion_date"):
        updates["status"] = "in_progress"

    # Recalculate scores with QI data merged in
    merged = {**incident, **updates}
    scores = scoring.calculate(merged)
    updates.update(scores)

    db.update_incident(incident_id, updates)

    # Save tasks
    summaries = request.form.getlist("task_summary")
    responsibles = request.form.getlist("task_responsible")
    due_dates = request.form.getlist("task_due_date")
    task_list = [
        {"summary": s, "responsible": r, "due_date": d}
        for s, r, d in zip(summaries, responsibles, due_dates)
        if s.strip()
    ]
    db.save_tasks(incident_id, task_list)

    flash("הדיון נשמר בהצלחה.", "success")
    return redirect(url_for("dashboard"))


@app.route("/dashboard")
def dashboard():
    denied = _require_role("qi_user", "super_user")
    if denied:
        return denied

    status_filter = request.args.get("status") or None
    incidents = db.list_incidents(status_filter=status_filter)
    awaiting_count = len([i for i in db.list_incidents() if i["status"] == "awaiting_discussion"])
    return render_template("dashboard.html", incidents=incidents, awaiting_count=awaiting_count)


@app.route("/reports/team")
def report_team():
    date = request.args.get("date") or None
    incidents = db.list_incidents(date_filter=date)
    participants = ""
    if incidents and incidents[0].get("participants"):
        try:
            participants = ", ".join(json.loads(incidents[0]["participants"]))
        except (ValueError, TypeError):
            pass
    return render_template("report_team.html", incidents=incidents,
                           selected_date=date, participants=participants)


@app.route("/reports/qi")
def report_qi():
    denied = _require_role("qi_user", "super_user")
    if denied:
        return denied

    date = request.args.get("date") or None
    incidents = db.list_incidents(date_filter=date)
    tasks_by_id = {inc["id"]: db.get_tasks(inc["id"]) for inc in incidents}
    participants = ""
    if incidents and incidents[0].get("participants"):
        try:
            participants = ", ".join(json.loads(incidents[0]["participants"]))
        except (ValueError, TypeError):
            pass
    return render_template("report_qi.html", incidents=incidents,
                           tasks_by_id=tasks_by_id,
                           selected_date=date, participants=participants)


@app.route("/export/csv")
def export_csv():
    denied = _require_role("super_user")
    if denied:
        return denied

    rows = db.export_all_csv()
    if not rows:
        flash("אין נתונים לייצוא.", "warning")
        return redirect(url_for("dashboard"))

    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=rows[0].keys())
    writer.writeheader()
    writer.writerows(rows)
    output.seek(0)

    return send_file(
        io.BytesIO(output.getvalue().encode("utf-8-sig")),
        mimetype="text/csv",
        as_attachment=True,
        download_name="ils_incidents.csv",
    )


if __name__ == "__main__":
    db.init_db()
    app.run(debug=os.getenv("FLASK_DEBUG", "false").lower() == "true", host="0.0.0.0", port=5000)
