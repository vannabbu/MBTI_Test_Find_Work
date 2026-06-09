import json
import logging
import os

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from sqlalchemy.exc import OperationalError, ProgrammingError

from dbs.connection import db
from models.answers import Answer
from models.personality_info import PersonalityInfo
from models.questions import Question
from models.result import Result
from models.user_test_history import UserTestHistory
from services.mbti_calculator import calculate_mbti
from services.mbti_prediction_client import (
    MBTIPredictionClientError,
    get_model_info,
    get_test_history,
    get_test_history_detail,
    predict_and_save_mbti,
)

logger = logging.getLogger(__name__)

views = Blueprint("views", __name__)


# ──────────────────────────────────────────────
# Public pages
# ──────────────────────────────────────────────

@views.route("/")
def home():
    return render_template("homepage.html")


@views.route("/contact")
def contact():
    return render_template("contact.html")


@views.route("/personalities")
def personalities():
    return render_template("personality.html")


@views.route("/register")
def register():
    return redirect(url_for("auth.register"))


@views.route("/login")
def login():
    return redirect(url_for("auth.login"))


# ──────────────────────────────────────────────
# MBTI Test  (GET = show, POST = submit)
# ──────────────────────────────────────────────

@views.route("/test", methods=["GET", "POST"])
def test():
    # Require login
    if "user_id" not in session:
        flash("Please log in to take the test.", "warning")
        return redirect(url_for("auth.login"))

    questions = Question.query.order_by(Question.id).all()
    if not questions:
        flash("No questions found in the database.", "danger")
        return render_template("testpage.html", questions=[], resume_question=1, saved_answers={})

    # ── POST: user submitted all 70 answers ──
    if request.method == "POST":
        answers: dict[str, int] = {}
        missing: list[int] = []

        for q in questions:
            val = request.form.get(f"q{q.id}")
            if val is None:
                missing.append(q.id)
            else:
                try:
                    score = int(val)
                    if 1 <= score <= 5:
                        answers[str(q.id)] = score
                    else:
                        missing.append(q.id)
                except (TypeError, ValueError):
                    missing.append(q.id)

        if missing:
            # Resume at the first unanswered question
            resume_idx = next(
                (i + 1 for i, q in enumerate(questions) if q.id in missing), 1
            )
            flash(f"Please answer all questions. Missing: {missing[:5]}", "warning")
            return render_template(
                "testpage.html",
                questions=questions,
                resume_question=resume_idx,
                saved_answers=answers,
            )

        user_id = session["user_id"]

        # ── Try FastAPI ML service ──
        mbti_type = None
        confidence = None
        probabilities = {}
        model_version = "rule-based"

        try:
            result_data = predict_and_save_mbti(
                answers={int(k): v for k, v in answers.items()},
                user_id=user_id,
                age=session.get("user_age"),
                gender=session.get("user_gender"),
            )
            mbti_type = result_data.get("prediction")
            confidence = result_data.get("confidence")
            probabilities = result_data.get("probabilities", {})
            model_version = result_data.get("model_version", "unknown")
            logger.info("ML prediction: %s (confidence=%.2f)", mbti_type, confidence or 0)
        except MBTIPredictionClientError as exc:
            logger.warning("FastAPI ML service unavailable, falling back to rule-based: %s", exc)

        # ── Fallback: rule-based MBTI ──
        if not mbti_type:
            mbti_type = calculate_mbti(answers)
            confidence = 1.0
            model_version = "rule-based-v1"
            logger.info("Rule-based MBTI: %s", mbti_type)

        # ── Save to answers table ──
        try:
            for q_id_str, score in answers.items():
                db.session.add(Answer(user_id=user_id, question_id=int(q_id_str), score=score))

            # Upsert result row
            existing = Result.query.filter_by(user_id=user_id).first()
            if existing:
                existing.mbti_type = mbti_type
            else:
                db.session.add(Result(user_id=user_id, mbti_type=mbti_type))

            # Save history row (Flask side, for local profile page)
            history_entry = UserTestHistory(
                user_id=user_id,
                predicted_mbti=mbti_type,
                confidence_score=confidence or 1.0,
                model_version=model_version,
                probabilities_json=json.dumps(probabilities) if probabilities else None,
            )
            db.session.add(history_entry)
            db.session.commit()
        except Exception as exc:
            db.session.rollback()
            logger.error("DB save failed: %s", exc)

        return redirect(url_for("views.result"))

    # ── GET: show test form ──
    return render_template(
        "testpage.html",
        questions=questions,
        resume_question=1,
        saved_answers={},
    )


# ──────────────────────────────────────────────
# Result page
# ──────────────────────────────────────────────

@views.route("/result")
def result():
    if "user_id" not in session:
        return redirect(url_for("auth.login"))

    user_id = session["user_id"]
    result_row = Result.query.filter_by(user_id=user_id).order_by(Result.id.desc()).first()
    mbti = result_row.mbti_type if result_row else "Unknown"

    # Latest history for confidence / probabilities
    confidence = None
    probabilities = {}
    try:
        latest = (
            UserTestHistory.query
            .filter_by(user_id=user_id)
            .order_by(UserTestHistory.created_at.desc(), UserTestHistory.id.desc())
            .first()
        )
        if latest:
            mbti = latest.predicted_mbti
            confidence = latest.confidence_score
            if latest.probabilities_json:
                try:
                    probabilities = json.loads(latest.probabilities_json)
                except json.JSONDecodeError:
                    pass
    except (OperationalError, ProgrammingError) as exc:
        logger.warning("Could not query history: %s", exc)

    info = PersonalityInfo.query.filter_by(code=mbti).first()

    return render_template(
        "result.html",
        mbti=mbti,
        confidence=confidence,
        probabilities=probabilities,
        info=info,
    )


# ──────────────────────────────────────────────
# Profile / History
# ──────────────────────────────────────────────

@views.route("/profile")
def profile():
    if "user_id" not in session:
        flash("Please log in to view your profile.", "warning")
        return redirect(url_for("auth.login"))

    user_id = session["user_id"]
    page = request.args.get("page", 1, type=int)

    # Safe fallback if table missing
    try:
        history_page = (
            UserTestHistory.query
            .filter_by(user_id=user_id)
            .order_by(UserTestHistory.created_at.desc(), UserTestHistory.id.desc())
            .paginate(page=page, per_page=10, error_out=False)
        )
    except (OperationalError, ProgrammingError) as exc:
        logger.error("user_test_history table missing: %s", exc)
        # Return empty paginate-like object via a simple namespace
        from types import SimpleNamespace
        history_page = SimpleNamespace(
            items=[],
            pages=0,
            page=1,
            has_prev=False,
            has_next=False,
            prev_num=None,
            next_num=None,
        )

    return render_template("profile.html", history_page=history_page)


@views.route("/profile/history/<int:history_id>")
def profile_history_detail(history_id: int):
    if "user_id" not in session:
        return redirect(url_for("auth.login"))

    user_id = session["user_id"]

    try:
        entry = UserTestHistory.query.filter_by(
            id=history_id, user_id=user_id
        ).first_or_404()
    except (OperationalError, ProgrammingError):
        flash("History not available.", "warning")
        return redirect(url_for("views.profile"))

    probabilities: dict[str, float] = {}
    if entry.probabilities_json:
        try:
            raw = json.loads(entry.probabilities_json)
            if isinstance(raw, dict):
                probabilities = {str(k): float(v) for k, v in raw.items()}
        except (json.JSONDecodeError, ValueError):
            pass

    top_3 = sorted(probabilities.items(), key=lambda x: x[1], reverse=True)[:3]
    top_3_list = [{"mbti": k, "confidence": v} for k, v in top_3]

    return render_template(
        "history_detail.html",
        entry=entry,
        probabilities=probabilities,
        top_3=top_3_list,
    )


# ──────────────────────────────────────────────
# Contact form submit
# ──────────────────────────────────────────────

@views.route("/submit", methods=["POST"])
def submit():
    from models.submit import Submit
    from sent_mail import send_email

    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip()
    subject = request.form.get("subject", "").strip()
    message = request.form.get("message", "").strip()

    if not all([name, email, subject, message]):
        return render_template("contact.html", message="Please fill in all fields.")

    data = Submit(name, email, subject, message)
    db.session.add(data)
    db.session.commit()

    try:
        send_email(name, email, message, subject)
    except Exception as exc:
        logger.warning("Email send failed: %s", exc)

    return render_template("success.html")


# ──────────────────────────────────────────────
# System Information
# ──────────────────────────────────────────────

@views.route("/system-information")
def system_information():
    fastapi_base_url = os.getenv("MBTI_MODEL_SERVICE_URL", "http://localhost:8001")

    model_info = None
    model_error = None
    try:
        model_info = get_model_info()
    except Exception as exc:
        model_error = str(exc)

    db_status = "Connected"
    try:
        db.session.execute(db.text("SELECT 1"))
    except Exception as exc:
        db_status = f"Error: {exc}"

    return render_template(
        "system_information.html",
        fastapi_base_url=fastapi_base_url,
        model_info=model_info,
        model_error=model_error,
        db_status=db_status,
    )