from io import BytesIO
from pathlib import Path

import pymupdf as fitz
from config import Config
from database.db import db
from database.models import Document


def _register_and_login(client):
    client.post("/register", data={
        "name": "Upload Student",
        "email": "upload@example.com",
        "password": "password123",
    })
    client.post("/login", data={
        "email": "upload@example.com",
        "password": "password123",
    })


def test_upload_requires_login(client):
    response = client.get("/upload")
    assert response.status_code in (302, 401)


def test_upload_configuration_allows_500_mb_pdfs():
    assert Config.MAX_PDF_SIZE == 500 * 1024 * 1024
    assert Config.MAX_CONTENT_LENGTH > Config.MAX_PDF_SIZE


def test_upload_rejects_file_over_configured_pdf_limit(client):
    _register_and_login(client)
    client.application.config["MAX_PDF_SIZE"] = 16

    response = client.post("/upload", data={
        "subject": "Test subject",
        "pdf": (BytesIO(b"x" * 17), "large.pdf"),
    }, content_type="multipart/form-data", follow_redirects=True)

    assert response.status_code == 200
    assert b"exceeds the 500 MB upload limit" in response.data
    assert list(Path(client.application.config["UPLOAD_FOLDER"]).iterdir()) == []


def test_request_over_flask_limit_shows_upload_error_page(client):
    _register_and_login(client)
    client.application.config["MAX_CONTENT_LENGTH"] = 64

    response = client.post("/upload", data={
        "subject": "Test subject",
        "pdf": (BytesIO(b"x" * 100), "large.pdf"),
    }, content_type="multipart/form-data")

    assert response.status_code == 413
    assert b"Requests are limited to PDFs up to 500 MB" in response.data


def test_scanned_pdf_is_kept_when_ocr_finds_no_text(client, monkeypatch):
    _register_and_login(client)
    pdf = fitz.open()
    pdf.new_page()
    pdf_bytes = pdf.tobytes()
    pdf.close()
    monkeypatch.setattr("routes.upload.extract_pdf_text", lambda _path: "")

    response = client.post("/upload", data={
        "subject": "Handwritten notes",
        "pdf": (BytesIO(pdf_bytes), "handwritten.pdf"),
    }, content_type="multipart/form-data", follow_redirects=True)

    with client.application.app_context():
        document = Document.query.one()
        document_id = document.id
        assert document.extracted_text == ""
    assert b"PDF uploaded, but OCR could not read text" in response.data
    assert b"Download original PDF" in response.data

    original_response = client.get(f"/documents/{document_id}/original")
    assert original_response.status_code == 200
    assert original_response.mimetype == "application/pdf"

    monkeypatch.setattr("routes.upload.extract_pdf_text", lambda _path: "Recognized handwritten study notes.")
    retry_response = client.post(
        f"/documents/{document_id}/retry-ocr",
        follow_redirects=True,
    )
    with client.application.app_context():
        document = db.session.get(Document, document_id)
        assert document.extracted_text == "Recognized handwritten study notes."
    assert b"OCR completed. Study notes are now available." in retry_response.data
    assert b"Generate Study Notes" in retry_response.data


def test_text_pdf_upload_generates_notes_automatically(client):
    _register_and_login(client)
    pdf = fitz.open()
    page = pdf.new_page()
    page.insert_text((72, 72), "Digital systems use binary values.")
    page.insert_text((72, 100), "A logic gate performs a Boolean operation.")
    pdf_bytes = pdf.tobytes()
    pdf.close()

    response = client.post("/upload", data={
        "subject": "Digital Electronics",
        "pdf": (BytesIO(pdf_bytes), "digital-notes.pdf"),
    }, content_type="multipart/form-data", follow_redirects=True)

    assert response.status_code == 200
    assert b"PDF uploaded and text extracted successfully" in response.data
    assert b"Study notes" in response.data
    with client.application.app_context():
        document = Document.query.one()
        assert document.extracted_text
        assert document.summary
        assert "Digital Electronics" in document.summary


def test_upload_rejects_a_non_pdf_file_with_pdf_extension(client):
    _register_and_login(client)
    response = client.post("/upload", data={
        "subject": "Invalid",
        "pdf": (BytesIO(b"not a PDF document"), "notes.pdf"),
    }, content_type="multipart/form-data", follow_redirects=True)

    assert response.status_code == 200
    assert b"is not a valid PDF" in response.data
