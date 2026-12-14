
import os
from functools import wraps

import psycopg2
from psycopg2.extras import RealDictCursor
from flask import (
    Flask,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-key")


def query(sql, params=(), fetch=None):
    conn = psycopg2.connect(os.environ["DATABASE_URL"])

    try:
        with conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(sql, params)

                if fetch == "one":
                    return cur.fetchone()
                if fetch == "all":
                    return cur.fetchall()

                return None
    finally:
        conn.close()


def initialize_database():
    query("""
        CREATE TABLE IF NOT EXISTS users (
            id SERIAL PRIMARY KEY,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)

    query("""
        CREATE TABLE IF NOT EXISTS tasks (
            id SERIAL PRIMARY KEY,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            title TEXT NOT NULL,
            done BOOLEAN NOT NULL DEFAULT FALSE
        )
    """)


initialize_database()


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return view(*args, **kwargs)

    return wrapped


@app.route("/")
@login_required
def index():
    search = request.args.get("q", "").strip()

    tasks = query(
        """
        SELECT * FROM tasks
        WHERE user_id = %s AND title ILIKE %s
        ORDER BY id
        """,
        (session["user_id"], f"%{search}%"),
        "all",
    )

    return render_template(
        "tasks.html",
        heading="My Tasks",
        tasks=tasks,
        search=search,
    )


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if len(username) < 3:
            flash("Username must be at least 3 characters")
        elif len(password) < 6:
            flash("Password must be at least 6 characters")
        else:
            user = query(
                """
                INSERT INTO users (username, password)
                VALUES (%s, %s)
                ON CONFLICT (username) DO NOTHING
                RETURNING id
                """,
                (username, generate_password_hash(password)),
                "one",
            )

            if user is None:
                flash("Username already taken")
            else:
                flash("Account created. Please log in.")
                return redirect(url_for("login"))

    return render_template("auth.html", heading="Register")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        user = query(
            "SELECT * FROM users WHERE username = %s",
            (username,),
            "one",
        )

        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            return redirect(url_for("index"))

        flash("Invalid username or password")

    return render_template("auth.html", heading="Login")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/add", methods=["POST"])
@login_required
def add():
    title = request.form.get("title", "").strip()

    if not title:
        flash("Task title is required")
    else:
        query(
            "INSERT INTO tasks (user_id, title) VALUES (%s, %s)",
            (session["user_id"], title),
        )

    return redirect(url_for("index"))


@app.route("/toggle/<int:task_id>", methods=["POST"])
@login_required
def toggle(task_id):
    query(
        """
        UPDATE tasks SET done = NOT done
        WHERE id = %s AND user_id = %s
        """,
        (task_id, session["user_id"]),
    )
    return redirect(url_for("index"))


@app.route("/delete/<int:task_id>", methods=["POST"])
@login_required
def delete(task_id):
    query(
        "DELETE FROM tasks WHERE id = %s AND user_id = %s",
        (task_id, session["user_id"]),
    )
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
