"""Single-user case history. Store aggregate observations only on explicit save."""
import io
import json
import os
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from flask import abort, jsonify, request, send_file
from itsdangerous import URLSafeSerializer, BadSignature
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen.canvas import Canvas


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def connect():
    folder = Path(os.getenv("LOCALAPPDATA") or Path.home()) / "SecurityLabPro"
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    db = sqlite3.connect(folder / "cases.sqlite3")
    db.row_factory = sqlite3.Row
    db.executescript("""
    CREATE TABLE IF NOT EXISTS cases(
        id INTEGER PRIMARY KEY, evidence TEXT UNIQUE, state TEXT, updated TEXT);
    CREATE TABLE IF NOT EXISTS changes(
        id INTEGER PRIMARY KEY, case_id INTEGER, state TEXT, note TEXT, created TEXT);
    """)
    return db


def score(row):
    parts = {"Watchlist match": 60 if row["hits"] else 0,
             "Model outlier": 30 if row["anomaly"] else 0,
             "20+ failures": 30 if row["failed"] >= 20 else 0}
    row["reasons"] = [f"{key} +{value}" for key, value in parts.items() if value]
    row["score"] = min(100, sum(parts.values()))


def make_pdf(case, changes):
    data = json.loads(case["evidence"])
    buf = io.BytesIO()
    pdf = Canvas(buf, pagesize=A4)
    pdf.setTitle("Security Lab Pro | Case " + str(case["id"]))
    y = 0

    def line(text, title=False):
        nonlocal y
        if y < 60:
            if y:
                pdf.showPage()
            pdf.setFillColorRGB(.04,.12,.21)
            pdf.rect(0,755,596,87,fill=1,stroke=0)
            pdf.setFillColorRGB(.45,.95,.82)
            pdf.setFont("Helvetica-Bold",16)
            pdf.drawString(38,790,f"Security Lab Pro   /   Case {case['id']}   /   {case['state']}")
            pdf.setFillColorRGB(.08,.17,.28)
            y = 720
        pdf.setFont("Helvetica-Bold" if title else "Helvetica", 12 if title else 10)
        pdf.drawString(38,y,text)
        y -= 24 if title else 18

    line("Authentication review", True)
    line(f"Source: {data['mode']}   |   Collected: {data['at']}   |   Window: {data['window']}")
    line(f"Priority: {data['level']}   |   Triage points: {data['score']}/100")
    line(f"Failed: {data['failed']}    Successful: {data['success']}    Sources: {data['sources']}    IP hits: {data['hits']}")
    line(" / ".join(data["reasons"]) or "No scoring rule triggered")
    line("Model evaluated: " + str(data["scored"]))
    line("Points guide review only. Confirm findings against authorized records.")
    line("Case history (UTC)", True)
    for item in changes:
        line(f"{item['created']}    {item['state']}")
        text = item["note"]
        while text:
            chunk = text[:100]
            while pdf.stringWidth(chunk,"Helvetica",10) > 500:
                chunk = chunk[:-1]
            line(chunk)
            text = text[len(chunk):]
    pdf.save()
    buf.seek(0)
    return buf


def install(app, token):
    signer = URLSafeSerializer(token, salt="case-evidence")

    def prepare(data, mode):
        timestamp = now()
        for row in data["rows"]:
            score(row)
            row.update(mode=mode, at=timestamp, scored=data["scored"])
            row["proof"] = signer.dumps(row)
        return data

    @app.post("/cases")
    def cases():
        body = request.get_json()
        if not isinstance(body, dict):
            abort(400)
        with closing(connect()) as db, db:
            if "proof" in body:
                try:
                    evidence = signer.loads(str(body["proof"]))
                except BadSignature:
                    return jsonify(error="Refresh the dashboard and select the observation again."),400
                raw = json.dumps(evidence,sort_keys=True)
                cur = db.execute("INSERT OR IGNORE INTO cases(evidence,state,updated) VALUES(?,?,?)",
                                 (raw,"Open",now()))
                if cur.rowcount:
                    db.execute("INSERT INTO changes(case_id,state,note,created) VALUES(?,?,?,?)",
                               (cur.lastrowid,"Open","Observation saved",now()))
            elif "id" in body:
                state = body.get("state")
                note = body.get("note")
                if (type(body["id"]) is not int or state not in ("Open","Investigating","Resolved")
                    or not isinstance(note,str) or not note.strip() or len(note)>500
                    or not note.strip().isascii() or not note.strip().isprintable()):
                    return jsonify(error="Enter a single line of 1–500 printable ASCII characters."),400
                if not db.execute("UPDATE cases SET state=?,updated=? WHERE id=?",
                                  (state,now(),body["id"])).rowcount:
                    abort(404)
                db.execute("INSERT INTO changes(case_id,state,note,created) VALUES(?,?,?,?)",
                           (body["id"],state,note.strip(),now()))
            records = []
            for case in db.execute("SELECT * FROM cases ORDER BY updated DESC,id DESC"):
                changes = db.execute("SELECT * FROM changes WHERE case_id=? ORDER BY id",(case["id"],))
                records.append(dict(id=case["id"],state=case["state"],data=json.loads(case["evidence"]),
                                    history=[dict(c) for c in changes]))
            return jsonify(records)

    @app.post("/cases/<int:number>/pdf")
    def export(number):
        with closing(connect()) as db:
            case = db.execute("SELECT * FROM cases WHERE id=?",(number,)).fetchone()
            if not case:
                abort(404)
            changes = db.execute("SELECT * FROM changes WHERE case_id=? ORDER BY id",(number,))
            return send_file(make_pdf(case,changes),mimetype="application/pdf",
                             as_attachment=True,download_name=f"case-{number}.pdf")
    return prepare
