from flask import Flask, render_template, render_template_string, request, redirect, url_for
import sqlite3
import math
import os

app = Flask(__name__)
DB = "school.db"

# ---------------- DB init & helpers ----------------
def init_db():
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS students(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        class TEXT NOT NULL
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS subjects(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS results(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER NOT NULL,
        subject_id INTEGER NOT NULL,
        ca INTEGER,
        exam INTEGER,
        total INTEGER,
        grade TEXT,
        FOREIGN KEY(student_id) REFERENCES students(id),
        FOREIGN KEY(subject_id) REFERENCES subjects(id)
    )""")
    conn.commit()
    conn.close()

def calculate_result(ca, exam):
    total = (int(ca) if ca is not None else 0) + (int(exam) if exam is not None else 0)
    if total >= 70: grade = "A"
    elif total >= 60: grade = "B"
    elif total >= 50: grade = "C"
    elif total >= 45: grade = "D"
    elif total >= 40: grade = "E"
    else: grade = "F"
    return total, grade

def get_subject_stats(subject_id, class_name):
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("""
        SELECT results.total
        FROM results
        JOIN students ON results.student_id = students.id
        WHERE results.subject_id=? AND students.class=?
    """, (subject_id, class_name))
    scores = [row[0] for row in c.fetchall()]
    conn.close()
    if not scores:
        return {"highest": 0, "lowest": 0, "average": 0}
    highest = max(scores)
    lowest = min(scores)
    average = (highest + lowest) / 2.0
    # if you want rounding:
    average = round(average, 2)
    return {"highest": highest, "lowest": lowest, "average": average}

def get_subject_positions(subject_id, class_name):
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("""
        SELECT students.id, results.total
        FROM results
        JOIN students ON results.student_id = students.id
        WHERE results.subject_id=? AND students.class=?
        ORDER BY results.total DESC
    """, (subject_id, class_name))
    rows = c.fetchall()
    conn.close()
    positions = {}
    rank = 1
    # tie-aware ranking: equal totals share same rank
    for i, (student_id, total) in enumerate(rows):
        if i > 0 and total < rows[i-1][1]:
            rank = i + 1
        # ordinal suffix
        suffix = "th"
        if rank % 10 == 1 and rank % 100 != 11: suffix = "st"
        elif rank % 10 == 2 and rank % 100 != 12: suffix = "nd"
        elif rank % 10 == 3 and rank % 100 != 13: suffix = "rd"
        positions[student_id] = f"{rank}{suffix}"
    return positions

init_db()

# ---------------- Routes ----------------
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/students", methods=["GET","POST"])
def students():
    conn = sqlite3.connect(DB); c = conn.cursor()
    if request.method == "POST":
        name = request.form["name"].strip()
        class_name = request.form["class"].strip()
        if name and class_name:
            c.execute("INSERT INTO students (name, class) VALUES (?, ?)", (name, class_name))
            conn.commit()
        return redirect(url_for("students"))
    c.execute("SELECT id, name, class FROM students ORDER BY name")
    students = c.fetchall()
    conn.close()
    return render_template("students.html", students=students)

@app.route("/subjects", methods=["GET","POST"])
def subjects():
    conn = sqlite3.connect(DB); c = conn.cursor()
    if request.method == "POST":
        name = request.form["name"].strip()
        if name:
            c.execute("INSERT INTO subjects (name) VALUES (?)", (name,))
            conn.commit()
        return redirect(url_for("subjects"))
    c.execute("SELECT id, name FROM subjects ORDER BY name")
    subjects = c.fetchall()
    conn.close()
    return render_template("subjects.html", subjects=subjects)

@app.route("/results", methods=["GET","POST"])
def results():
    conn = sqlite3.connect(DB); c = conn.cursor()
    if request.method == "POST":
        student_id = int(request.form["student_id"])
        subject_id = int(request.form["subject_id"])
        ca = int(request.form.get("ca", 0))
        exam = int(request.form.get("exam", 0))
        total, grade = calculate_result(ca, exam)
        # upsert: avoid duplicates for same student/subject
        c.execute("""SELECT id FROM results WHERE student_id=? AND subject_id=?""", (student_id, subject_id))
        existing = c.fetchone()
        if existing:
            c.execute("""UPDATE results SET ca=?, exam=?, total=?, grade=? WHERE id=?""",
                      (ca, exam, total, grade, existing[0]))
        else:
            c.execute("""INSERT INTO results(student_id, subject_id, ca, exam, total, grade)
                         VALUES (?, ?, ?, ?, ?, ?)""", (student_id, subject_id, ca, exam, total, grade))
        conn.commit()
        return redirect(url_for("results"))
    # GET: render
    c.execute("SELECT id, name, class FROM students ORDER BY name")
    students = c.fetchall()
    c.execute("SELECT id, name FROM subjects ORDER BY name")
    subjects = c.fetchall()
    # show existing results optionally
    c.execute("""SELECT r.id, s.name, sub.name, r.ca, r.exam, r.total, r.grade
                 FROM results r
                 JOIN students s ON r.student_id=s.id
                 JOIN subjects sub ON r.subject_id=sub.id
                 ORDER BY s.name, sub.name""")
    all_results = c.fetchall()
    conn.close()
    return render_template("results.html", students=students, subjects=subjects, all_results=all_results)

@app.route("/reports")
def reports():
    # list classes for selection
    conn = sqlite3.connect(DB); c = conn.cursor()
    c.execute("SELECT DISTINCT class FROM students ORDER BY class")
    classes = [row[0] for row in c.fetchall()]
    conn.close()
    # default page shows explanation and class select UI in template
    return render_template("reports.html", classes=classes, report_data=None, class_name=None)

@app.route("/reports/view")
def reports_view():
    # view report table for selected class (not printable version)
    class_name = request.args.get("class")
    if not class_name:
        return redirect(url_for("reports"))

    conn = sqlite3.connect(DB); c = conn.cursor()
    c.execute("""SELECT r.id, s.id, s.name, s.class, sub.id, sub.name, r.ca, r.exam, r.total, r.grade
                 FROM results r
                 JOIN students s ON r.student_id=s.id
                 JOIN subjects sub ON r.subject_id=sub.id
                 WHERE s.class=?
                 ORDER BY s.name, sub.name""", (class_name,))
    rows = c.fetchall()
    conn.close()

    # Build report_data using required column names:
    report_data = []
    # compute per-subject stats & positions once per subject
    # collect unique subject ids present
    subject_ids = sorted({row[4] for row in rows})
    subject_stats = {}
    subject_positions = {}
    for sid in subject_ids:
        subject_stats[sid] = get_subject_stats(sid, class_name)
        subject_positions[sid] = get_subject_positions(sid, class_name)

    for r in rows:
        student_id = r[1]; subject_id = r[4]
        stats = subject_stats[subject_id]
        positions = subject_positions[subject_id]
        report_data.append({
            "student": r[2],
            "subject": r[5],
            "ca": r[6],
            "exam": r[7],
            "total": r[8],
            "subject_highest_score": stats["highest"],
            "subject_lowest_score": stats["lowest"],
            "subject_average": stats["average"],
            "grade": r[9],
            "subject_position": positions.get(student_id, "")
        })

    # also provide classes list for top-level navigation
    conn = sqlite3.connect(DB); c = conn.cursor()
    c.execute("SELECT DISTINCT class FROM students ORDER BY class")
    classes = [row[0] for row in c.fetchall()]
    conn.close()

    return render_template("reports.html", classes=classes, report_data=report_data, class_name=class_name)

# ---------------- Printable endpoints ----------------
@app.route("/reports/print_class/<class_name>")
def print_class(class_name):
    """
    Generates a printable HTML page with one report card per student in class_name.
    The page auto-invokes window.print() so teacher can save/print to PDF straight away.
    """
    conn = sqlite3.connect(DB); c = conn.cursor()
    # get all students in class ordered by name
    c.execute("SELECT id, name FROM students WHERE class=? ORDER BY name", (class_name,))
    students = c.fetchall()

    # For each student build their subject rows
    class_cards = []
    # Precompute subject stats & positions for class (for all subjects present)
    c.execute("""SELECT DISTINCT sub.id, sub.name
                 FROM subjects sub
                 JOIN results r ON r.subject_id = sub.id
                 JOIN students s ON r.student_id = s.id
                 WHERE s.class = ?""", (class_name,))
    subject_list = c.fetchall()
    subject_stats = {sid: get_subject_stats(sid, class_name) for sid, _ in subject_list}
    subject_positions = {sid: get_subject_positions(sid, class_name) for sid, _ in subject_list}

    for stu in students:
        sid = stu[0]
        sname = stu[1]
        # fetch all results for this student in this class (should be same class)
        c.execute("""SELECT sub.id, sub.name, r.ca, r.exam, r.total, r.grade
                     FROM results r
                     JOIN subjects sub ON r.subject_id = sub.id
                     WHERE r.student_id = ?""", (sid,))
        rows = c.fetchall()
        subject_rows = []
        for subid, subname, ca, exam, total, grade in rows:
            stats = subject_stats.get(subid, {"highest":0,"lowest":0,"average":0})
            pos = subject_positions.get(subid, {}).get(sid, "")
            subject_rows.append({
                "subject": subname,
                "ca": ca,
                "exam": exam,
                "total": total,
                "subject_highest_score": stats["highest"],
                "subject_lowest_score": stats["lowest"],
                "subject_average": stats["average"],
                "grade": grade,
                "subject_position": pos
            })
        class_cards.append({"student_name": sname, "subjects": subject_rows})

    conn.close()

    # Render a printable HTML. Each student's card is separated by a page-break.
    printable = render_template_string("""
    <!doctype html>
    <html>
    <head>
      <meta charset="utf-8"/>
      <title>Print - Class {{class_name}}</title>
      <style>
        body{font-family:Arial;margin:20px}
        .card{border:1px solid #ccc;padding:12px;border-radius:6px;margin-bottom:18px}
        table{width:100%;border-collapse:collapse;margin-top:10px}
        th,td{border:1px solid #ddd;padding:6px;text-align:center}
        thead{background:#f3f3f3}
        .sign{margin-top:20px;display:flex;justify-content:space-between}
        .stamp{width:120px;height:60px;border:1px dashed #aaa;text-align:center;padding-top:20px}
        .page-break{page-break-after:always}
      </style>
    </head>
    <body onload="window.print()">
      <h1>Class: {{class_name}} - All Student Reports</h1>
      {% for card in class_cards %}
        <div class="card">
          <div style="display:flex;justify-content:space-between;align-items:center">
            <div>
              <h2>{{card.student_name}}</h2>
              <div>School: ____________________</div>
              <div>Class: {{class_name}}</div>
            </div>
            <div style="text-align:center">
              <!-- placeholder logo -->
              <div style="width:120px;height:80px;border:1px solid #ddd;display:flex;align-items:center;justify-content:center">Logo</div>
            </div>
          </div>

          <table>
            <thead>
              <tr>
                <th>Subject</th><th>CA</th><th>Exam</th><th>Total</th>
                <th>Subject Highest Score</th><th>Subject Lowest Score</th><th>Subject Average</th>
                <th>Grade</th><th>Subject Position</th>
              </tr>
            </thead>
            <tbody>
            {% for s in card.subjects %}
              <tr>
                <td>{{s.subject}}</td>
                <td>{{s.ca}}</td>
                <td>{{s.exam}}</td>
                <td>{{s.total}}</td>
                <td>{{s.subject_highest_score}}</td>
                <td>{{s.subject_lowest_score}}</td>
                <td>{{s.subject_average}}</td>
                <td>{{s.grade}}</td>
                <td>{{s.subject_position}}</td>
              </tr>
            {% endfor %}
            </tbody>
          </table>

          <div class="sign">
            <div>Form Teacher: ____________________</div>
            <div>Principal: ____________________</div>
          </div>
        </div>
        <div class="page-break"></div>
      {% endfor %}
    </body>
    </html>
    """, class_name=class_name, class_cards=class_cards)
    return printable

@app.route("/reports/print_student/<int:student_id>")
def print_student(student_id):
    conn = sqlite3.connect(DB); c = conn.cursor()
    # student info
    c.execute("SELECT id, name, class FROM students WHERE id=?", (student_id,))
    s = c.fetchone()
    if not s:
        conn.close()
        return "Student not found", 404
    sid, sname, sclass = s
    # subject stats and positions for class
    c.execute("""SELECT DISTINCT sub.id, sub.name
                 FROM subjects sub
                 JOIN results r ON r.subject_id=sub.id
                 JOIN students st ON r.student_id=st.id
                 WHERE st.class = ?""", (sclass,))
    subject_list = c.fetchall()
    subject_stats = {sid_: get_subject_stats(sid_, sclass) for sid_, _ in subject_list}
    subject_positions = {sid_: get_subject_positions(sid_, sclass) for sid_, _ in subject_list}
    # student results
    c.execute("""SELECT sub.id, sub.name, r.ca, r.exam, r.total, r.grade
                 FROM results r
                 JOIN subjects sub ON r.subject_id=sub.id
                 WHERE r.student_id=?""", (student_id,))
    rows = c.fetchall()
    conn.close()

    subject_rows = []
    for subid, subname, ca, exam, total, grade in rows:
        stats = subject_stats.get(subid, {"highest":0,"lowest":0,"average":0})
        pos = subject_positions.get(subid, {}).get(student_id, "")
        subject_rows.append({
            "subject": subname,
            "ca": ca,
            "exam": exam,
            "total": total,
            "subject_highest_score": stats["highest"],
            "subject_lowest_score": stats["lowest"],
            "subject_average": stats["average"],
            "grade": grade,
            "subject_position": pos
        })

    printable = render_template_string("""
    <!doctype html>
    <html><head><meta charset="utf-8"><title>Report - {{sname}}</title>
      <style>
        body{font-family:Arial;margin:20px}
        .card{border:1px solid #ccc;padding:12px;border-radius:6px}
        table{width:100%;border-collapse:collapse;margin-top:10px}
        th,td{border:1px solid #ddd;padding:6px;text-align:center}
      </style>
    </head>
    <body onload="window.print()">
      <div class="card">
        <h1>{{sname}}</h1>
        <div>Class: {{sclass}}</div>
        <table>
          <thead><tr>
            <th>Subject</th><th>CA</th><th>Exam</th><th>Total</th>
            <th>Subject Highest Score</th><th>Subject Lowest Score</th><th>Subject Average</th>
            <th>Grade</th><th>Subject Position</th>
          </tr></thead>
          <tbody>
            {% for r in subject_rows %}
              <tr>
                <td>{{r.subject}}</td><td>{{r.ca}}</td><td>{{r.exam}}</td><td>{{r.total}}</td>
                <td>{{r.subject_highest_score}}</td><td>{{r.subject_lowest_score}}</td><td>{{r.subject_average}}</td>
                <td>{{r.grade}}</td><td>{{r.subject_position}}</td>
              </tr>
            {% endfor %}
          </tbody>
        </table>
        <div style="margin-top:20px">Form Teacher: ____________________ &nbsp;&nbsp; Principal: ____________________</div>
      </div>
    </body>
    </html>
    """, sname=sname, sclass=sclass, subject_rows=subject_rows)
    return printable

# ---------------- Run ----------------
if __name__ == "__main__":
    # ensure DB file exists
    init_db()
    app.run(debug=True)
