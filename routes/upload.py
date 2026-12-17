import os
import uuid
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app, Response, send_file
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from database.db import db
from database.models import Document, StudyActivity
from ai.pdf_processor import extract_pdf_text
from ai.summarizer import generate_summary, markdown_to_safe_html, _build_sections
from ai.visualizer import create_topic_diagram

upload_bp = Blueprint("upload", __name__)


@upload_bp.route("/upload", methods=["GET", "POST"])
@login_required
def upload():
    if request.method == "POST":
        file = request.files.get("pdf")
        subject = request.form.get("subject", "").strip()
        if not file or not file.filename:
            flash("Please select a PDF.", "error")
            return redirect(url_for("upload.upload"))
        if not file.filename.lower().endswith(".pdf"):
            flash("Only PDF files are allowed.", "error")
            return redirect(url_for("upload.upload"))
        if not subject:
            flash("Please enter the subject.", "error")
            return redirect(url_for("upload.upload"))

        original_name = secure_filename(file.filename)
        if not original_name:
            flash("Please use a valid PDF filename.", "error")
            return redirect(url_for("upload.upload"))
        unique_name = f"{uuid.uuid4().hex}_{original_name}"
        save_path = os.path.join(current_app.config["UPLOAD_FOLDER"], unique_name)
        try:
            os.makedirs(current_app.config["UPLOAD_FOLDER"], exist_ok=True)
            file.save(save_path)
            if os.path.getsize(save_path) > current_app.config["MAX_PDF_SIZE"]:
                os.remove(save_path)
                flash("The PDF exceeds the 500 MB upload limit.", "error")
                return redirect(url_for("upload.upload"))
            with open(save_path, "rb") as uploaded_pdf:
                is_pdf = uploaded_pdf.read(5) == b"%PDF-"
            if not is_pdf:
                os.remove(save_path)
                flash("The selected file is not a valid PDF.", "error")
                return redirect(url_for("upload.upload"))
            extracted_text = extract_pdf_text(save_path)
            generated_summary = ""
            if extracted_text:
                generated_summary = generate_summary(extracted_text, subject)
            document = Document(
                user_id=current_user.id, filename=original_name, subject=subject,
                stored_path=save_path, extracted_text=extracted_text,
                summary=generated_summary,
            )
            db.session.add(document)
            db.session.flush()
            db.session.add(StudyActivity(user_id=current_user.id, document_id=document.id, activity_type="pdf_upload", details=f"Uploaded {subject}"))
            db.session.commit()
            if extracted_text:
                flash("PDF uploaded and text extracted successfully.", "success")
            else:
                flash("PDF uploaded, but OCR could not read text from it. The original file is saved.", "warning")
            return redirect(url_for("upload.summary", document_id=document.id))
        except Exception as exc:
            db.session.rollback()
            if os.path.exists(save_path):
                os.remove(save_path)
            flash(str(exc), "error")
            return redirect(url_for("upload.upload"))
    return render_template("upload.html")


@upload_bp.route("/documents/<int:document_id>/original")
@login_required
def original_pdf(document_id):
    document = Document.query.filter_by(id=document_id, user_id=current_user.id).first_or_404()
    return send_file(
        document.stored_path,
        mimetype="application/pdf",
        as_attachment=True,
        download_name=document.filename,
    )


@upload_bp.route("/documents/<int:document_id>/retry-ocr", methods=["POST"])
@login_required
def retry_ocr(document_id):
    document = Document.query.filter_by(id=document_id, user_id=current_user.id).first_or_404()
    try:
        extracted_text = extract_pdf_text(document.stored_path)
        if not extracted_text:
            flash("OCR still could not read text from this PDF. Try a clearer, upright scan.", "warning")
        else:
            document.extracted_text = extracted_text
            db.session.commit()
            flash("OCR completed. Study notes are now available.", "success")
    except Exception as exc:
        db.session.rollback()
        flash(f"OCR could not be retried: {exc}", "error")
    return redirect(url_for("upload.summary", document_id=document.id))


@upload_bp.route("/documents/<int:document_id>/summary")
@login_required
def summary(document_id):
    document = Document.query.filter_by(id=document_id, user_id=current_user.id).first_or_404()
    rendered_notes = (document.summary or "").replace("/documents/TOPIC_DIAGRAM_ID/", f"/documents/{document.id}/")
    return render_template("notes.html", document=document, summary_html=markdown_to_safe_html(rendered_notes))


@upload_bp.route("/documents/<int:document_id>/generate-summary", methods=["POST"])
@login_required
def generate_local_summary(document_id):
    document = Document.query.filter_by(id=document_id, user_id=current_user.id).first_or_404()
    try:
        document.summary = generate_summary(document.extracted_text or "", document.subject)
        db.session.add(StudyActivity(user_id=current_user.id, document_id=document.id, activity_type="notes_generated", details=f"Generated notes for {document.subject}"))
        db.session.commit()
        flash("Study notes generated locally from your PDF.", "success")
    except Exception as exc:
        db.session.rollback()
        flash(f"Study notes could not be generated: {exc}", "error")
    return redirect(url_for("upload.summary", document_id=document.id))


@upload_bp.route("/documents/<int:document_id>/topic-diagram.svg")
@login_required
def topic_diagram(document_id):
    document = Document.query.filter_by(id=document_id, user_id=current_user.id).first_or_404()
    topic_number = request.args.get("topic", type=int)
    sections = _build_sections(document.extracted_text or "", document.subject)
    if topic_number and 1 <= topic_number <= len(sections):
        topic_title, topic_text = sections[topic_number - 1]
        svg = create_topic_diagram(topic_text, topic_title)
    else:
        svg = create_topic_diagram(document.extracted_text or "", document.subject)
    return Response(svg, mimetype="image/svg+xml", headers={"Cache-Control": "no-store"})
