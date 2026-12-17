from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from database.db import db
from database.models import Document, Quiz, Question, Attempt, Answer, StudyActivity
from ai.quiz_generator import evaluate_answer, generate_questions, normalize_answer_letter

quiz_bp = Blueprint("quiz", __name__)


@quiz_bp.route("/documents/<int:document_id>/generate-quiz", methods=["POST"])
@login_required
def generate_quiz(document_id):
    document = Document.query.filter_by(id=document_id, user_id=current_user.id).first_or_404()
    topic = request.form.get("topic", "").strip()
    difficulty = request.form.get("difficulty", "Medium")
    try:
        question_count = int(request.form.get("question_count", "20"))
    except (TypeError, ValueError):
        question_count = 0
    if not topic or difficulty not in {"Easy", "Medium", "Hard"} or not 1 <= question_count <= 50:
        flash("Enter a topic and choose a valid difficulty.", "error")
        return redirect(url_for("upload.summary", document_id=document.id))
    try:
        items = generate_questions(document.extracted_text or "", topic, difficulty, question_count)
        quiz = Quiz(user_id=current_user.id, document_id=document.id, topic=topic,
                    difficulty=difficulty, total_questions=len(items))
        db.session.add(quiz)
        db.session.flush()
        for item in items:
            options = item["options"]
            db.session.add(Question(
                quiz_id=quiz.id, document_id=document.id, topic=topic,
                question_text=item["question"], option_a=options["A"],
                option_b=options["B"], option_c=options["C"], option_d=options["D"],
                correct_answer=item["answer"], explanation=item["explanation"],
                difficulty=difficulty))
        db.session.add(StudyActivity(user_id=current_user.id, document_id=document.id, activity_type="quiz_generated", details=f"Generated quiz: {topic}"))
        db.session.commit()
        if len(items) < question_count:
            flash(f"Generated {len(items)} unique questions. The PDF did not contain enough distinct topic-specific material for {question_count} questions.", "success")
        else:
            flash(f"Successfully generated {len(items)} questions.", "success")
        return redirect(url_for("quiz.take_quiz", quiz_id=quiz.id))
    except Exception as exc:
        db.session.rollback()
        flash(f"Local quiz generation failed: {exc}", "error")
        return redirect(url_for("upload.summary", document_id=document.id))


@quiz_bp.route("/quiz/<int:quiz_id>")
@login_required
def take_quiz(quiz_id):
    quiz = Quiz.query.filter_by(id=quiz_id, user_id=current_user.id).first_or_404()
    questions = Question.query.filter_by(quiz_id=quiz.id).all()
    return render_template("quiz.html", quiz=quiz, questions=questions)


@quiz_bp.route("/quiz/<int:quiz_id>/submit", methods=["POST"])
@login_required
def submit_quiz(quiz_id):
    quiz = Quiz.query.filter_by(id=quiz_id, user_id=current_user.id).first_or_404()
    questions = Question.query.filter_by(quiz_id=quiz.id).all()
    if not questions:
        flash("This quiz has no questions.", "error")
        return redirect(url_for("quiz.take_quiz", quiz_id=quiz.id))

    score = 0
    review = []
    for question in questions:
        selected = normalize_answer_letter(request.form.get(f"q_{question.id}", ""))
        correct = evaluate_answer(selected, question.correct_answer)
        score += int(correct)
        review.append((question, selected, correct))

    attempt = Attempt(user_id=current_user.id, document_id=quiz.document_id,
                      quiz_id=quiz.id, score=score, total_questions=len(questions))
    db.session.add(attempt)
    db.session.flush()
    db.session.add(StudyActivity(user_id=current_user.id, document_id=quiz.document_id, activity_type="quiz_completed", details=f"Completed {quiz.topic}: {score}/{len(questions)}"))
    for question, selected, correct in review:
        db.session.add(Answer(attempt_id=attempt.id, question_id=question.id,
                              selected_answer=selected, is_correct=correct))
    db.session.commit()
    percentage = round(score / len(questions) * 100, 2)
    answers_data = []
    for question, selected, correct in review:
        option_values = {
            "A": question.option_a,
            "B": question.option_b,
            "C": question.option_c,
            "D": question.option_d,
        }
        answers_data.append({
            "question": question,
            "selected": selected,
            "selected_text": option_values.get(selected, ""),
            "correct_answer_text": option_values.get(question.correct_answer, ""),
            "correct": correct,
        })
    return render_template("quiz_result.html", quiz=quiz, score=score,
                           total=len(questions), percentage=percentage,
                           answers_data=answers_data)
