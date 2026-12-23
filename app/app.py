"""TaskTrack: a small Flask task manager that stores its data in MySQL."""
import os
import time

import pymysql
from flask import Flask, flash, redirect, render_template, request, url_for

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY") or os.urandom(24)

CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS tasks (
    id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(120) NOT NULL,
    done BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
"""


def get_connection():
    """Open a connection to the database server named in the environment."""
    return pymysql.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        port=int(os.environ.get("DB_PORT", "3306")),
        user=os.environ.get("DB_USER", "tasktrack"),
        password=os.environ.get("DB_PASSWORD", ""),
        database=os.environ.get("DB_NAME", "tasktrack"),
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=True,
        connect_timeout=5,
    )


def run_query(sql, params=()):
    """Run one SQL statement and return any rows it produces."""
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(sql, params)
            return cursor.fetchall()
    finally:
        connection.close()


def init_db(attempts=30, delay=2):
    """Create the table, waiting for the database server if needed."""
    for attempt in range(1, attempts + 1):
        try:
            run_query(CREATE_TABLE)
            return
        except pymysql.err.OperationalError:
            if attempt == attempts:
                raise
            time.sleep(delay)


@app.get("/")
def index():
    """Show every task, newest first."""
    tasks = run_query("SELECT id, title, done FROM tasks ORDER BY id DESC")
    return render_template("index.html", tasks=tasks)


@app.post("/tasks")
def add_task():
    """Save a new task."""
    title = request.form.get("title", "").strip()
    if not title:
        flash("Task title cannot be empty.", "error")
    elif len(title) > 120:
        flash("Task title must be 120 characters or fewer.", "error")
    else:
        run_query("INSERT INTO tasks (title) VALUES (%s)", (title,))
        flash("Task added.", "success")
    return redirect(url_for("index"))


@app.post("/tasks/<int:task_id>/toggle")
def toggle_task(task_id):
    """Switch a task between pending and done."""
    run_query("UPDATE tasks SET done = NOT done WHERE id = %s", (task_id,))
    return redirect(url_for("index"))


@app.post("/tasks/<int:task_id>/delete")
def delete_task(task_id):
    """Delete a task."""
    run_query("DELETE FROM tasks WHERE id = %s", (task_id,))
    flash("Task deleted.", "success")
    return redirect(url_for("index"))


@app.get("/health")
def health():
    """Report whether the app can reach its database server."""
    try:
        run_query("SELECT 1")
    except pymysql.err.MySQLError:
        return {"status": "error", "database": "unreachable"}, 503
    return {"status": "ok", "database": "connected"}
