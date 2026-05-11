# app.py
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_socketio import SocketIO

from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "task_secret_key"


# =========================
# DATABASE CONNECTION
# =========================
def get_db_connection():
    conn = sqlite3.connect("task_management.db")
    conn.row_factory = sqlite3.Row
    return conn


# =========================
# CREATE TABLES
# =========================
def create_tables():

    conn = get_db_connection()
    cursor = conn.cursor()

    # USERS TABLE
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL
    )
    """)

    # TASKS TABLE
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS tasks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        description TEXT NOT NULL,
        priority TEXT NOT NULL,
        status TEXT NOT NULL,
        due_date TEXT NOT NULL,
        user_id INTEGER
    )
    """)

    conn.commit()
    conn.close()


create_tables()


# =========================
# HOME
# =========================
@app.route("/")
def home():
    return redirect(url_for("login"))


# =========================
# REGISTER
# =========================
@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form["name"]
        email = request.form["email"]
        password = generate_password_hash(request.form["password"])

        conn = get_db_connection()
        cursor = conn.cursor()

        try:
            cursor.execute(
                "INSERT INTO users (name, email, password) VALUES (?, ?, ?)",
                (name, email, password)
            )

            conn.commit()

            flash("Registration Successful")
            return redirect(url_for("login"))

        except:
            flash("Email already exists")

        finally:
            conn.close()

    return render_template("register.html")


# =========================
# LOGIN
# =========================
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute(
            "SELECT * FROM users WHERE email = ?",
            (email,)
        )

        user = cursor.fetchone()
        conn.close()

        if user and check_password_hash(user["password"], password):

            session["user_id"] = user["id"]
            session["user_name"] = user["name"]

            return redirect(url_for("dashboard"))

        else:
            flash("Invalid Email or Password")

    return render_template("login.html")


# =========================
# DASHBOARD
# =========================
@app.route("/dashboard")
def dashboard():

    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT * FROM tasks WHERE user_id = ?",
        (session["user_id"],)
    )

    tasks = cursor.fetchall()

    total_tasks = len(tasks)

    conn.close()

    return render_template(
        "dashboard.html",
        tasks=tasks,
        total_tasks=total_tasks,
        user_name=session["user_name"]
    )


# =========================
# ADD TASK
# =========================
@app.route("/add_task", methods=["POST"])
def add_task():

    if "user_id" not in session:
        return redirect(url_for("login"))

    title = request.form["title"]
    description = request.form["description"]
    priority = request.form["priority"]
    due_date = request.form["due_date"]

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
    INSERT INTO tasks
    (title, description, priority, status, due_date, user_id)
    VALUES (?, ?, ?, ?, ?, ?)
    """,
    (
        title,
        description,
        priority,
        "Pending",
        due_date,
        session["user_id"]
    ))

    conn.commit()
    conn.close()

    flash("Task Added Successfully")

    return redirect(url_for("dashboard"))


# =========================
# UPDATE TASK STATUS
# =========================
@app.route("/complete_task/<int:id>")
def complete_task(id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
    UPDATE tasks
    SET status = ?
    WHERE id = ?
    """,
    ("Completed", id))

    conn.commit()
    conn.close()

    flash("Task Completed")

    return redirect(url_for("dashboard"))


# =========================
# DELETE TASK
# =========================
@app.route("/delete_task/<int:id>")
def delete_task(id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute(
        "DELETE FROM tasks WHERE id = ?",
        (id,)
    )

    conn.commit()
    conn.close()

    flash("Task Deleted")

    return redirect(url_for("dashboard"))


# =========================
# LOGOUT
# =========================
@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("login"))


# =========================
# RUN APP
# =========================
if __name__ == "__main__":
    app.run(debug=True)
    from flask_socketio import SocketIO
socketio = SocketIO()

def create_app():
    app = Flask(__name__)
    # ... your existing config
    socketio.init_app(app)
    # ... rest
    return app

if __name__ == "__main__":
    app = create_app()
    socketio.run(app, debug=True)  # Changed from app.run
    from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_socketio import SocketIO  # NEW LINE 1

db = SQLAlchemy()
socketio = SocketIO()  # NEW LINE 2

def create_app():
    app = Flask(__name__)
    
    app.config['SECRET_KEY'] = 'dev-secret-key-change-this'
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///taskpulse.db'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    
    db.init_app(app)
    socketio.init_app(app)  # NEW LINE 3
    
    from routes.auth_routes import auth
    app.register_blueprint(auth)
    
    with app.app_context():
        db.create_all()
    
    return app

if __name__ == "__main__":
    app = create_app()
    socketio.run(app, debug=True)  # CHANGED: was app.run()