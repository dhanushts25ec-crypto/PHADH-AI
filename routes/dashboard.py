from collections import defaultdict
from datetime import datetime, timedelta, timezone
from flask import Blueprint, render_template
from flask_login import login_required, current_user
from database.models import Document, Quiz, Attempt, StudyActivity


dashboard_bp = Blueprint("dashboard", __name__)


def _percent(score, total):
    return round((score / total) * 100, 1) if total else 0


@dashboard_bp.route("/dashboard")
@login_required
def dashboard():
    documents = (Document.query.filter_by(user_id=current_user.id)
                 .order_by(Document.created_at.desc()).all())
    quizzes = (Quiz.query.filter_by(user_id=current_user.id)
               .order_by(Quiz.created_at.desc()).all())
    attempts = (Attempt.query.filter_by(user_id=current_user.id)
                .order_by(Attempt.created_at.asc()).all())

    total_attempts = len(attempts)
    total_questions = sum(a.total_questions for a in attempts)
    total_correct = sum(a.score for a in attempts)
    average_score = _percent(total_correct, total_questions)
    best_score = max((_percent(a.score, a.total_questions) for a in attempts), default=0)

    # Trend uses the latest 10 attempts in chronological order.
    recent_attempts = attempts[-10:]
    trend_labels = [a.created_at.strftime("%d %b") for a in recent_attempts]
    trend_values = [_percent(a.score, a.total_questions) for a in recent_attempts]

    # Build lookup maps because the existing models use foreign keys without ORM relationships.
    documents_by_id = {doc.id: doc for doc in documents}
    quizzes_by_id = {quiz.id: quiz for quiz in quizzes}

    # Group attempts by the subject of the PDF used for each quiz.
    subject_totals = defaultdict(lambda: {"correct": 0, "questions": 0, "attempts": 0})
    for attempt in attempts:
        document = documents_by_id.get(attempt.document_id)
        subject = document.subject if document else "Other"
        subject_totals[subject]["correct"] += attempt.score
        subject_totals[subject]["questions"] += attempt.total_questions
        subject_totals[subject]["attempts"] += 1
    subject_labels = list(subject_totals.keys())
    subject_values = [
        _percent(values["correct"], values["questions"])
        for values in subject_totals.values()
    ]
    subject_analysis = [
        {"name": name, "average": subject_values[i], "attempts": subject_totals[name]["attempts"]}
        for i, name in enumerate(subject_labels)
    ]
    subject_analysis.sort(key=lambda item: item["average"])

    # Topic performance is based on quiz attempts and the quiz's topic.
    topic_totals = defaultdict(lambda: {"correct": 0, "questions": 0})
    for attempt in attempts:
        quiz = quizzes_by_id.get(attempt.quiz_id)
        topic = quiz.topic if quiz else "General"
        topic_totals[topic]["correct"] += attempt.score
        topic_totals[topic]["questions"] += attempt.total_questions
    topic_analysis = [
        {"name": name, "average": _percent(v["correct"], v["questions"]), "questions": v["questions"]}
        for name, v in topic_totals.items()
    ]
    topic_analysis.sort(key=lambda item: item["average"])

    # Seven-day activity count. Attempts and explicitly logged events both count.
    today = datetime.now(timezone.utc).date()
    activity_days = []
    activity_values = []
    for offset in range(6, -1, -1):
        day = today - timedelta(days=offset)
        start = datetime.combine(day, datetime.min.time(), tzinfo=timezone.utc)
        end = start + timedelta(days=1)
        attempt_count = sum(1 for a in attempts if a.created_at and start <= _aware(a.created_at) < end)
        event_count = StudyActivity.query.filter(
            StudyActivity.user_id == current_user.id,
            StudyActivity.activity_type != "quiz_completed",
            StudyActivity.created_at >= start,
            StudyActivity.created_at < end,
        ).count()
        activity_days.append(day.strftime("%a"))
        activity_values.append(attempt_count + event_count)

    activities = (StudyActivity.query.filter_by(user_id=current_user.id)
                  .order_by(StudyActivity.created_at.desc()).limit(6).all())
    recent_quizzes = quizzes[:5]

    if not attempts:
        learning_level = "Not rated yet"
        level_description = "Complete your first practice quiz to discover your learning level."
    elif average_score >= 80:
        learning_level = "Advanced"
        level_description = "Excellent progress. Keep challenging yourself with harder topics."
    elif average_score >= 60:
        learning_level = "Intermediate"
        level_description = "Good foundation. Focus on the topics where your score is lower."
    else:
        learning_level = "Beginner"
        level_description = "Build your foundation with short revision sessions and practice quizzes."

    recommendations = []
    if topic_analysis:
        weakest = topic_analysis[0]
        if weakest["average"] < 75:
            recommendations.append(f"Revise {weakest['name']} — your current quiz average is {weakest['average']}%.")
        strongest = topic_analysis[-1]
        if strongest["name"] != weakest["name"]:
            recommendations.append(f"Keep practising {strongest['name']} to maintain your {strongest['average']}% score.")
    if not recommendations:
        recommendations.append("Complete more topic-wise quizzes to receive personalised revision suggestions.")

    chart_data = {
        "trend": {"labels": trend_labels, "values": trend_values},
        "subjects": {"labels": subject_labels, "values": subject_values},
        "topics": {"labels": [x["name"] for x in topic_analysis],
                   "values": [x["average"] for x in topic_analysis]},
        "activity": {"labels": activity_days, "values": activity_values},
    }
    return render_template(
        "dashboard.html", documents=documents, quizzes=quizzes,
        total_attempts=total_attempts, total_questions=total_questions,
        average_score=average_score, best_score=best_score,
        learning_level=learning_level, level_description=level_description,
        subject_analysis=subject_analysis, topic_analysis=topic_analysis,
        recommendations=recommendations, recent_quizzes=recent_quizzes,
        activities=activities, chart_data=chart_data,
    )


def _aware(value):
    """SQLite may return naive datetimes even for timezone-aware columns."""
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)
