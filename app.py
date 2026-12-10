import hmac
import os
import secrets
import sqlite3
from functools import wraps

from flask import (
    Flask,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)


STATUSES = ("Pending", "In Progress", "Resolved")


def create_app(test_config=None):
    app = Flask(__name__)
    database_path = os.environ.get("DATABASE_PATH")
    if database_path is None:
        if os.environ.get("VERCEL") == "1":
            database_path = "/tmp/classroom_power.db"
        else:
            database_path = os.path.join(app.instance_path, "complaints.db")

    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-only-change-this-secret"),
        ADMIN_USERNAME=os.environ.get("ADMIN_USERNAME", "admin"),
        ADMIN_PASSWORD=os.environ.get("ADMIN_PASSWORD", "classroom123"),
        DATABASE=database_path,
    )
    if test_config:
        app.config.update(test_config)

    os.makedirs(os.path.dirname(os.path.abspath(app.config["DATABASE"])), exist_ok=True)

    with app.app_context():
        init_db()

    def admin_required(view):
        @wraps(view)
        def wrapped_view(**kwargs):
            if not session.get("is_admin"):
                return redirect(url_for("admin_login"))
            return view(**kwargs)

        return wrapped_view

    @app.route("/")
    def home():
        return render_template("index.html")

    @app.route("/report", methods=("POST",))
    def report():
        student_name = request.form.get("student_name", "").strip()
        classroom = request.form.get("classroom", "").strip()
        row_number = request.form.get("row_number", "").strip()
        description = request.form.get("description", "").strip()

        if not all((student_name, classroom, row_number, description)):
            flash("Please complete every field before submitting.", "error")
            return redirect(url_for("home", _anchor="report"))
        if (
            len(student_name) > 80
            or len(classroom) > 40
            or len(row_number) > 20
            or len(description) > 1000
        ):
            flash("One or more answers are too long. Please shorten them and try again.", "error")
            return redirect(url_for("home", _anchor="report"))

        reference = secrets.token_hex(6).upper()
        database = get_db()
        database.execute(
            """
            INSERT INTO complaints
                (reference, student_name, classroom, row_number, description)
            VALUES (?, ?, ?, ?, ?)
            """,
            (reference, student_name, classroom, row_number, description),
        )
        database.commit()
        return render_template("submitted.html", reference=reference)

    @app.route("/status", methods=("POST",))
    def complaint_status():
        reference = request.form.get("reference", "").strip().upper()
        complaint = get_db().execute(
            """
            SELECT reference, classroom, row_number, status, created_at
            FROM complaints
            WHERE reference = ?
            """,
            (reference,),
        ).fetchone()
        if complaint is None:
            flash("We could not find that reference. Check it and try again.", "error")
            return redirect(url_for("home", _anchor="track"))
        return render_template("status.html", complaint=complaint)

    @app.route("/admin/login", methods=("GET", "POST"))
    def admin_login():
        if session.get("is_admin"):
            return redirect(url_for("admin_dashboard"))

        if request.method == "POST":
            username = request.form.get("username", "")
            password = request.form.get("password", "")
            valid_username = hmac.compare_digest(username, app.config["ADMIN_USERNAME"])
            valid_password = hmac.compare_digest(password, app.config["ADMIN_PASSWORD"])
            if valid_username and valid_password:
                session.clear()
                session["is_admin"] = True
                return redirect(url_for("admin_dashboard"))
            flash("The username or password was not correct.", "error")

        return render_template("admin_login.html")

    @app.route("/admin")
    @admin_required
    def admin_dashboard():
        database = get_db()
        complaints = database.execute(
            "SELECT * FROM complaints ORDER BY created_at DESC, id DESC"
        ).fetchall()
        totals = database.execute(
            """
            SELECT COUNT(*) AS total,
                COALESCE(SUM(status = 'Pending'), 0) AS pending,
                COALESCE(SUM(status = 'In Progress'), 0) AS in_progress,
                COALESCE(SUM(status = 'Resolved'), 0) AS resolved
            FROM complaints
            """
        ).fetchone()
        return render_template(
            "admin_dashboard.html", complaints=complaints, totals=totals, statuses=STATUSES
        )

    @app.route("/admin/complaints/<int:complaint_id>/status", methods=("POST",))
    @admin_required
    def update_status(complaint_id):
        status = request.form.get("status", "")
        if status not in STATUSES:
            flash("Choose a valid complaint status.", "error")
        else:
            result = get_db().execute(
                "UPDATE complaints SET status = ? WHERE id = ?",
                (status, complaint_id),
            )
            get_db().commit()
            if result.rowcount:
                flash("Complaint status updated.", "success")
            else:
                flash("That complaint could not be found.", "error")
        return redirect(url_for("admin_dashboard"))

    @app.route("/admin/logout", methods=("POST",))
    @admin_required
    def admin_logout():
        session.clear()
        return redirect(url_for("home"))

    app.teardown_appcontext(close_db)
    return app


def get_db():
    if "database" not in g:
        g.database = sqlite3.connect(current_app_config_database())
        g.database.row_factory = sqlite3.Row
    return g.database


def current_app_config_database():
    from flask import current_app

    return current_app.config["DATABASE"]


def close_db(_error=None):
    database = g.pop("database", None)
    if database is not None:
        database.close()


def init_db():
    database = sqlite3.connect(current_app_config_database())
    database.execute(
        """
        CREATE TABLE IF NOT EXISTS complaints (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            reference TEXT NOT NULL UNIQUE,
            student_name TEXT NOT NULL,
            classroom TEXT NOT NULL,
            row_number TEXT NOT NULL,
            description TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Pending'
                CHECK (status IN ('Pending', 'In Progress', 'Resolved')),
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    database.commit()
    database.close()


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)