import sqlite3
from datetime import datetime, date
from flask import Flask, request, redirect, url_for, render_template, g

app = Flask(__name__)
DB = "tasks.db"

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB)
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()

def init_db():
    with sqlite3.connect(DB) as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                priority INTEGER NOT NULL DEFAULT 2,
                due_date TEXT,
                done INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            )
        """)
        db.commit()

@app.route("/")
def index():
    db = get_db()
    rows = db.execute("""
        SELECT * FROM tasks
        ORDER BY done ASC, priority ASC, due_date IS NULL, due_date ASC
    """).fetchall()
    today = date.today().isoformat()
    tasks = []
    for r in rows:
        overdue = bool(r["due_date"] and not r["done"] and r["due_date"] < today)
        tasks.append({**dict(r), "overdue": overdue})
    return render_template("index.html", tasks=tasks)

@app.route("/add", methods=["POST"])
def add():
    title = request.form.get("title", "").strip()
    if not title:
        return redirect(url_for("index"))
    priority = int(request.form.get("priority", 2))
    due_date = request.form.get("due_date") or None
    db = get_db()
    db.execute(
        "INSERT INTO tasks (title, priority, due_date, created_at) VALUES (?, ?, ?, ?)",
        (title, priority, due_date, datetime.utcnow().isoformat()),
    )
    db.commit()
    return redirect(url_for("index"))

@app.route("/toggle/<int:task_id>", methods=["POST"])
def toggle(task_id):
    db = get_db()
    db.execute("UPDATE tasks SET done = 1 - done WHERE id = ?", (task_id,))
    db.commit()
    return redirect(url_for("index"))

@app.route("/delete/<int:task_id>", methods=["POST"])
def delete(task_id):
    db = get_db()
    db.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    db.commit()
    return redirect(url_for("index"))

@app.route("/edit/<int:task_id>", methods=["GET", "POST"])
def edit(task_id):
    db = get_db()
    task = db.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    if not task:
        return redirect(url_for("index"))
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        if title:
            db.execute(
                "UPDATE tasks SET title = ?, priority = ?, due_date = ? WHERE id = ?",
                (
                    title,
                    int(request.form.get("priority", 2)),
                    request.form.get("due_date") or None,
                    task_id,
                ),
            )
            db.commit()
            return redirect(url_for("index"))
    return render_template("edit.html", task=dict(task))

if __name__ == "__main__":
    init_db()
    app.run(debug=True)