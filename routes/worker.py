from flask import Blueprint, flash, redirect, render_template, request, url_for

from database import get_db_connection, log_activity
from ml_model.model_utils import get_recommendations

worker_bp = Blueprint("worker", __name__)


def _validate_worker_form(form):
    errors = []
    required_fields = ["name", "phone", "skills", "state", "area", "expected_salary"]
    for field in required_fields:
        if not (form.get(field) or "").strip():
            errors.append(f"{field.replace('_', ' ').title()} is required.")
    try:
        if float(form.get("expected_salary", 0)) <= 0:
            errors.append("Expected salary must be greater than zero.")
    except ValueError:
        errors.append("Expected salary must be a valid number.")
    if len((form.get("phone") or "").strip()) < 10:
        errors.append("Phone number must be at least 10 digits.")
    return errors


@worker_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        errors = _validate_worker_form(request.form)
        if errors:
            for error in errors:
                flash(error, "error")
            return render_template("worker_register.html", page_title="Worker Registration")

        connection = get_db_connection()
        try:
            cursor = connection.execute(
                """
                INSERT INTO workers (name, phone, skills, state, area, expected_salary, language)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    request.form["name"].strip(),
                    request.form["phone"].strip(),
                    request.form["skills"].strip(),
                    request.form["state"].strip(),
                    request.form["area"].strip(),
                    float(request.form["expected_salary"]),
                    request.form.get("language", "en").strip() or "en",
                ),
            )
            worker_id = cursor.lastrowid
            connection.commit()
            log_activity("worker", worker_id, "registered", "Worker profile created")
            return redirect(url_for("worker.dashboard", worker_id=worker_id))
        except Exception as exc:
            flash(f"Could not register worker: {exc}", "error")
        finally:
            connection.close()
    return render_template("worker_register.html", page_title="Worker Registration")


@worker_bp.route("/<int:worker_id>/dashboard")
def dashboard(worker_id):
    connection = get_db_connection()
    worker = connection.execute("SELECT * FROM workers WHERE id = ?", (worker_id,)).fetchone()
    applications = connection.execute(
        """
        SELECT applications.*, jobs.title, jobs.location, jobs.payment
        FROM applications
        JOIN jobs ON jobs.id = applications.job_id
        WHERE applications.worker_id = ?
        ORDER BY applications.created_at DESC
        """,
        (worker_id,),
    ).fetchall()
    connection.close()
    if not worker:
        flash("Worker not found.", "error")
        return redirect(url_for("main.landing"))
    return render_template(
        "worker_dashboard.html",
        page_title="Worker Dashboard",
        worker=worker,
        applications=applications,
    )


@worker_bp.route("/<int:worker_id>/recommendations")
def recommendations(worker_id):
    connection = get_db_connection()
    worker = connection.execute("SELECT * FROM workers WHERE id = ?", (worker_id,)).fetchone()
    jobs = connection.execute("SELECT * FROM jobs WHERE status = 'open' ORDER BY created_at DESC").fetchall()
    if not worker:
        connection.close()
        flash("Worker not found.", "error")
        return redirect(url_for("main.landing"))
    recommended_jobs = get_recommendations(worker, jobs)
    for item in recommended_jobs:
        connection.execute(
            """
            INSERT INTO matches (worker_id, job_id, match_score)
            VALUES (?, ?, ?)
            ON CONFLICT(worker_id, job_id) DO UPDATE SET match_score = excluded.match_score
            """,
            (worker_id, item["job"]["id"], item["score"]),
        )
    connection.commit()
    connection.close()
    return render_template(
        "worker_recommendations.html",
        page_title="Recommended Jobs",
        worker=worker,
        recommendations=recommended_jobs,
    )


@worker_bp.route("/<int:worker_id>/apply/<int:job_id>", methods=["POST"])
def apply(worker_id, job_id):
    connection = get_db_connection()
    worker = connection.execute("SELECT * FROM workers WHERE id = ?", (worker_id,)).fetchone()
    job = connection.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
    if not worker or not job:
        connection.close()
        flash("Worker or job not found.", "error")
        return redirect(url_for("main.landing"))

    connection.execute(
        "INSERT OR IGNORE INTO applications (worker_id, job_id) VALUES (?, ?)",
        (worker_id, job_id),
    )
    connection.commit()
    connection.close()
    log_activity("worker", worker_id, "applied", f"Applied to job #{job_id}")
    flash("Application submitted. Navigation is ready.", "message")
    return redirect(url_for("worker.navigate", worker_id=worker_id, job_id=job_id))


@worker_bp.route("/<int:worker_id>/navigate/<int:job_id>")
def navigate(worker_id, job_id):
    connection = get_db_connection()
    worker = connection.execute("SELECT * FROM workers WHERE id = ?", (worker_id,)).fetchone()
    job = connection.execute(
        """
        SELECT jobs.*, hirers.name AS hirer_name, hirers.phone AS hirer_phone
        FROM jobs
        JOIN hirers ON hirers.id = jobs.hirer_id
        WHERE jobs.id = ?
        """,
        (job_id,),
    ).fetchone()
    connection.close()
    if not worker or not job:
        flash("Navigation details unavailable.", "error")
        return redirect(url_for("main.landing"))
    return render_template(
        "navigation.html",
        page_title="Navigation",
        worker=worker,
        job=job,
    )
