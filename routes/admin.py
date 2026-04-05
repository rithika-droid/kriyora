from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from database import get_db_connection
from werkzeug.security import check_password_hash

admin_bp = Blueprint("admin", __name__)


def _is_admin_authenticated():
    return bool(session.get("admin_user"))


@admin_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        password = (request.form.get("password") or "").strip()
        connection = get_db_connection()
        admin_user = connection.execute(
            "SELECT * FROM admin_users WHERE username = ?",
            (username,),
        ).fetchone()
        connection.close()
        if admin_user and check_password_hash(admin_user["password"], password):
            session["admin_user"] = admin_user["username"]
            return redirect(url_for("admin.dashboard"))
        flash("Invalid admin credentials.", "error")
    return render_template("admin_login.html", page_title="Admin Login")


@admin_bp.route("/logout")
def logout():
    session.pop("admin_user", None)
    return redirect(url_for("admin.login"))


@admin_bp.route("/dashboard")
def dashboard():
    if not _is_admin_authenticated():
        return redirect(url_for("admin.login"))

    query = (request.args.get("q") or "").strip()
    location = (request.args.get("location") or "").strip()
    connection = get_db_connection()

    workers_sql = "SELECT * FROM workers WHERE 1=1"
    hirers_sql = "SELECT * FROM hirers WHERE 1=1"
    jobs_sql = """
        SELECT jobs.*, hirers.name AS hirer_name
        FROM jobs
        JOIN hirers ON hirers.id = jobs.hirer_id
        WHERE 1=1
    """

    worker_params = []
    hirer_params = []
    job_params = []

    if query:
        workers_sql += " AND (name LIKE ? OR phone LIKE ? OR skills LIKE ?)"
        hirers_sql += " AND (name LIKE ? OR phone LIKE ?)"
        jobs_sql += " AND (jobs.title LIKE ? OR jobs.description LIKE ? OR jobs.required_skill LIKE ?)"
        like = f"%{query}%"
        worker_params.extend([like, like, like])
        hirer_params.extend([like, like])
        job_params.extend([like, like, like])

    if location:
        workers_sql += " AND (state LIKE ? OR area LIKE ?)"
        hirers_sql += " AND location LIKE ?"
        jobs_sql += " AND jobs.location LIKE ?"
        location_like = f"%{location}%"
        worker_params.extend([location_like, location_like])
        hirer_params.append(location_like)
        job_params.append(location_like)

    workers = connection.execute(workers_sql + " ORDER BY created_at DESC", worker_params).fetchall()
    hirers = connection.execute(hirers_sql + " ORDER BY created_at DESC", hirer_params).fetchall()
    jobs = connection.execute(jobs_sql + " ORDER BY jobs.created_at DESC", job_params).fetchall()
    activity_logs = connection.execute(
        "SELECT * FROM activity_logs ORDER BY created_at DESC LIMIT 20"
    ).fetchall()
    connection.close()

    return render_template(
        "admin_dashboard.html",
        page_title="Admin Dashboard",
        workers=workers,
        hirers=hirers,
        jobs=jobs,
        activity_logs=activity_logs,
        query=query,
        location=location,
    )
