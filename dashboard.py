"""Single-user dashboard for a trusted local computer."""

import csv
import io
import json
import re
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from flask import Flask, abort, jsonify, render_template, request, send_file
from openpyxl import Workbook
from reportlab.pdfgen.canvas import Canvas

from sheets import LAYOUTS, SAMPLES, decode, form, scan

app = Flask(__name__)
app.config.update(
    MAX_CONTENT_LENGTH=16 * 1024 * 1024,
    TRUSTED_HOSTS=["localhost", "127.0.0.1"],
    DATABASE=Path(app.instance_path) / "results.sqlite3",
)


@app.before_request
def local_only():
    if request.method == "POST" and request.headers.get("X-OMR") != "1":
        abort(403)


@app.after_request
def private(response):
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    return response


@app.errorhandler(413)
def size_error(_):
    return jsonify(error="Upload must be under 16 MB in total."), 413


@app.errorhandler(ValueError)
def invalid(error):
    return jsonify(error=str(error)), 400


def key_rows(data, n):
    if len(data) > 64000:
        raise ValueError("Key exceeds 64 KB.")
    result = {}
    try:
        for row in csv.reader(io.StringIO(data.decode("utf-8-sig")), strict=True):
            if not row:
                continue
            q, answer = [v.strip().upper() for v in row]
            if not result and q == "QUESTION" and answer == "ANSWER":
                continue
            if not re.fullmatch(r"Q?[1-9][0-9]{0,2}", q):
                raise ValueError
            number = int(q.lstrip("Q"))
            if (
                number > n
                or number in result
                or len(answer) != 1
                or answer not in LAYOUTS[n]
            ):
                raise ValueError
            result[number] = answer
        if len(result) != n:
            raise ValueError
    except (ValueError, csv.Error):
        raise ValueError(
            f"Provide one CSV row per question from 1 to {n}, e.g. q1,A. Allowed answers: {LAYOUTS[n]}."
        ) from None
    return [result[i + 1] for i in range(n)]


def database():
    path = Path(app.config["DATABASE"])
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path)
    db.execute(
        "CREATE TABLE IF NOT EXISTS attempts (id INTEGER PRIMARY KEY, data TEXT NOT NULL)"
    )
    return db


def results():
    with closing(database()) as db:
        return [
            dict(json.loads(data), id=i)
            for i, data in db.execute("SELECT id,data FROM attempts ORDER BY id DESC")
        ]


@app.get("/")
def home():
    return render_template("dashboard.html")


@app.get("/form/<int:n>")
def blank(n):
    if n not in (50, 100):
        abort(404)
    return send_file(
        io.BytesIO(form(n)),
        mimetype="application/pdf",
        as_attachment=True,
        download_name=f"sheet-{n}.pdf",
    )


@app.get("/example/<kind>")
def example(kind):
    files = {
        "scan": "answer-key/using-csv/adrian_omr.png",
        "key": "answer-key/using-csv/answer_key.csv",
        "eleven": "sample4/IMG_20201116_143512.jpg",
    }
    if kind not in files:
        abort(404)
    return send_file(SAMPLES / files[kind], as_attachment=True)


@app.get("/key/<int:n>")
def key_template(n):
    if n not in LAYOUTS:
        abort(404)
    data = "Question,Answer\n" + "".join(f"q{i+1},\n" for i in range(n))
    return send_file(
        io.BytesIO(data.encode()),
        mimetype="text/csv",
        as_attachment=True,
        download_name=f"key-{n}.csv",
    )


@app.post("/scan")
def recognize():
    n = request.form.get("layout", type=int)
    if n not in LAYOUTS or not {"sheet", "key"} <= request.files.keys():
        raise ValueError("Choose a layout, a scan and a CSV answer key.")
    key = key_rows(request.files["key"].read(), n)
    image = decode(request.files["sheet"].read())
    try:
        answers = scan(image, n)
    except Exception:
        raise ValueError(
            "Scan failed. Check the layout and keep the full sheet upright and in focus."
        ) from None
    return jsonify(key=key, answers=answers)


@app.get("/results")
def history():
    return jsonify(results())


@app.post("/results")
def save():
    data = request.get_json()
    if not isinstance(data, dict):
        abort(400)
    record = {}
    for field in ("name", "roll", "exam"):
        v = data.get(field)
        if (
            not isinstance(v, str)
            or not v.strip()
            or len(v) > 70
            or not v.isprintable()
        ):
            raise ValueError(
                "Enter a student name, roll number and exam (up to 70 characters each)."
            )
        record[field] = v.strip()
    key, answers = data.get("key"), data.get("answers")
    if (
        not isinstance(key, list)
        or len(key) not in LAYOUTS
        or not isinstance(answers, list)
        or len(answers) != len(key)
    ):
        raise ValueError("Check the answer count.")
    choices = list(LAYOUTS[len(key)])
    if any(k not in choices for k in key) or any(
        a not in choices + ["", "*"] for a in answers
    ):
        raise ValueError("Review the selected answers.")
    correct = sum(a == b for a, b in zip(answers, key))
    record.update(
        key=key,
        answers=answers,
        score=correct,
        total=len(key),
        date=datetime.now(timezone.utc).isoformat(timespec="seconds"),
    )
    with closing(database()) as db, db:
        row = db.execute("INSERT INTO attempts(data) VALUES (?)", (json.dumps(record),))
        record["id"] = row.lastrowid
    return jsonify(record), 201


@app.get("/report/<int:rid>/<fmt>")
def report(rid, fmt):
    with closing(database()) as db:
        row = db.execute("SELECT data FROM attempts WHERE id=?", (rid,)).fetchone()
    if not row or fmt not in ("xlsx", "pdf"):
        abort(404)
    r = json.loads(row[0])
    rows = [
        ["Student", r["name"]],
        ["Roll number", r["roll"]],
        ["Exam", r["exam"]],
        ["Date (UTC)", r["date"]],
        ["Score", f'{r["score"]} / {r["total"]}'],
        [],
        ["Question", "Response", "Key", "Result"],
    ]
    for i, (a, k) in enumerate(zip(r["answers"], r["key"]), 1):
        rows.append(
            [
                str(i),
                a or "-",
                k,
                (
                    "Correct"
                    if a == k
                    else "Blank" if not a else "Multiple" if a == "*" else "Wrong"
                ),
            ]
        )
    out = io.BytesIO()
    if fmt == "xlsx":
        book = Workbook()
        sheet = book.active
        sheet.title = "Result"
        for col, width in zip("ABCD", [20, 75, 15, 20]):
            sheet.column_dimensions[col].width = width
        for i, values in enumerate(rows, 1):
            for j, value in enumerate(values, 1):
                cell = sheet.cell(i, j, value)
                cell.data_type = "s"
        sheet.freeze_panes = "A8"
        book.save(out)
    else:
        pdf = Canvas(out, pagesize=(595, 842))
        for offset in range(7, len(rows), 32):
            pdf.setFillColorRGB(0.1, 0.18, 0.33)
            pdf.setFont("Helvetica-Bold", 18)
            pdf.drawString(42, 790, f"OMR Sheet Checker   /   Result #{rid}")
            for i, values in enumerate(rows[:7] + rows[offset : offset + 32]):
                y = 752 - i * 18
                if i == 6:
                    pdf.setFillColorRGB(0.89, 0.95, 0.98)
                    pdf.rect(36, y - 5, 520, 18, fill=1, stroke=0)
                pdf.setFillColorRGB(0.1, 0.18, 0.33)
                font = "Helvetica-Bold" if i in (4, 6) else "Helvetica"
                for x, value in zip([42, 165, 307, 425], values):
                    pdf.setFont(
                        font, min(10, 380 / max(pdf.stringWidth(value, font, 1), 1))
                    )
                    pdf.drawString(x, y, value)
            pdf.showPage()
        pdf.save()
    out.seek(0)
    return send_file(out, as_attachment=True, download_name=f"result-{rid}.{fmt}")


if __name__ == "__main__":
    import sys
    import webbrowser

    from werkzeug.serving import make_server

    with make_server("127.0.0.1", 5050, app) as server:
        url = "http://127.0.0.1:5050"
        print(f"Dashboard ready at {url}")
        if "--open" in sys.argv:
            webbrowser.open(url)
        server.serve_forever()
