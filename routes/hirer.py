from flask import Blueprint, flash, redirect, render_template, request, url_for

from database import get_db_connection, log_activity
from ml_model.model_utils import predict_category

hirer_bp = Blueprint("hirer", __name__)


def _validate_hirer_form(form):
    errors = []
    for field in ["name", "phone", "location"]:
        if not (form.get(field) or "").strip():
            errors.append(f"{field.title()} is required.")
    if len((form.get("phone") or "").strip()) < 10:
        errors.append("Phone number must be at least 10 digits.")
    return errors


def _validate_job_form(form):
    errors = []
    for field in ["title", "description", "payment", "location", "required_skill"]:
        if not (form.get(field) or "").strip():
            errors.append(f"{field.replace('_', ' ').title()} is required.")
    try:
        if float(form.get("payment", 0)) <= 0:
            errors.append("Payment must be greater than zero.")
    except ValueError:
        errors.append("Payment must be a valid number.")
    return errors


@hirer_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        errors = _validate_hirer_form(request.form)
        if errors:
            for error in errors:
                flash(error, "error")
            return render_template("hirer_register.html", page_title="Hirer Registration")

        connection = get_db_connection()
        try:
            cursor = connection.execute(
                "INSERT INTO hirers (name, phone, location, language) VALUES (?, ?, ?, ?)",
                (
                    request.form["name"].strip(),
                    request.form["phone"].strip(),
                    request.form["location"].strip(),
                    request.form.get("language", "en").strip() or "en",
                ),
            )
            hirer_id = cursor.lastrowid
            connection.commit()
            log_activity("hirer", hirer_id, "registered", "Hirer profile created")
            return redirect(url_for("hirer.dashboard", hirer_id=hirer_id))
        except Exception as exc:
            flash(f"Could not register hirer: {exc}", "error")
        finally:
            connection.close()
    return render_template("hirer_register.html", page_title="Hirer Registration")


@hirer_bp.route("/<int:hirer_id>/dashboard")
def dashboard(hirer_id):
    connection = get_db_connection()
    hirer = connection.execute("SELECT * FROM hirers WHERE id = ?", (hirer_id,)).fetchone()
    jobs = connection.execute(
        "SELECT * FROM jobs WHERE hirer_id = ? ORDER BY created_at DESC",
        (hirer_id,),
    ).fetchall()
    connection.close()
    if not hirer:
        flash("Hirer not found.", "error")
        return redirect(url_for("main.landing"))
    return render_template(
        "hirer_dashboard.html",
        page_title="Hirer Dashboard",
        hirer=hirer,
        jobs=jobs,
    )


@hirer_bp.route("/<int:hirer_id>/jobs/new", methods=["GET", "POST"])
def post_job(hirer_id):
    connection = get_db_connection()
    hirer = connection.execute("SELECT * FROM hirers WHERE id = ?", (hirer_id,)).fetchone()
    connection.close()
    if not hirer:
        flash("Hirer not found.", "error")
        return redirect(url_for("main.landing"))

    if request.method == "POST":
        errors = _validate_job_form(request.form)
        if errors:
            for error in errors:
                flash(error, "error")
            return render_template("job_post.html", page_title="Post Job", hirer=hirer)

        category = predict_category(
            f"{request.form['required_skill']} {request.form['title']} {request.form['description']}"
        )
        connection = get_db_connection()
        cursor = connection.execute(
            """
            INSERT INTO jobs (hirer_id, title, description, payment, location, required_skill, category)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                hirer_id,
                request.form["title"].strip(),
                request.form["description"].strip(),
                float(request.form["payment"]),
                request.form["location"].strip(),
                request.form["required_skill"].strip(),
                category,
            ),
        )
        job_id = cursor.lastrowid
        connection.commit()
        connection.close()
        log_activity("hirer", hirer_id, "posted_job", f"Posted job #{job_id}")
        return redirect(url_for("hirer.dashboard", hirer_id=hirer_id))

    return render_template("job_post.html", page_title="Post Job", hirer=hirer)


@hirer_bp.route("/<int:hirer_id>/jobs/<int:job_id>/toggle", methods=["POST"])
def toggle_job(hirer_id, job_id):
    connection = get_db_connection()
    job = connection.execute(
        "SELECT status FROM jobs WHERE id = ? AND hirer_id = ?",
        (job_id, hirer_id),
    ).fetchone()
    if not job:
        connection.close()
        flash("Job not found.", "error")
        return redirect(url_for("hirer.dashboard", hirer_id=hirer_id))
    next_status = "closed" if job["status"] == "open" else "open"
    connection.execute(
        "UPDATE jobs SET status = ? WHERE id = ? AND hirer_id = ?",
        (next_status, job_id, hirer_id),
    )
    connection.commit()
    connection.close()
    log_activity("hirer", hirer_id, "updated_job", f"Set job #{job_id} to {next_status}")
    return redirect(url_for("hirer.dashboard", hirer_id=hirer_id))
