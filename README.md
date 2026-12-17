# PHADH - Personalised PDF Learning

PHADH is an offline-first Flask application that helps students turn PDF study
material into structured notes and source-grounded multiple-choice quizzes.
It uses local text extraction and local rule-based generation; it does not
require a cloud AI API or API key.

## Features

- Upload PDFs up to 500 MB.
- Extract selectable text in reading order.
- Use offline OCR for scanned, image-only PDFs when the OCR engine is available.
- Generate topic-wise study notes with explanations, key terms and revision points.
- Generate SVG concept maps for detected topics.
- Create 1-50 practice questions from the uploaded document.
- Submit answers and review the selected choice, correct choice and explanation.
- View saved scores, trends and weekly study activity on the dashboard.

## Requirements

- Windows or another environment supported by Python and PyMuPDF.
- Python 3.10 or newer.
- A virtual environment is recommended.

## Setup

From the `PadhAI` project directory in PowerShell:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:5000`.

Set a strong `SECRET_KEY` in `.env` before deployment. `.env` should not contain
API credentials or be committed to source control.

If PowerShell activation is blocked, activate from Command Prompt:

```bat
venv\Scripts\activate.bat
```

## Running Tests

```powershell
python -m pytest -q
```

## How Generation Works

PyMuPDF extracts PDF text. The notes generator organises readable source
sentences into topic sections and uses those sentences for explanations and
key points. The quiz generator uses distinct statements from the extracted
text as both questions and answer choices, so displayed choices remain
grounded in the PDF.

After submission, answer evaluation compares the normalised selected letter
with the stored correct letter. Unanswered or invalid choices are marked
incorrect. The result page shows the selected and correct answer text.

## OCR and Accuracy

Scanned PDFs may require OCR. OCR quality varies with scan resolution,
rotation, contrast and handwriting; generated notes and quizzes should be
checked against the original PDF. RapidOCR is used through the installed
`rapidocr` package, or through `rapidocr_onnxruntime` when that compatibility
package is present.

The application is an extractive, rule-based MVP, not a factual-claim verifier
or large-language-model service. It cannot validate whether every source PDF
statement is medically or scientifically correct.

## Storage and Limits

- SQLite stores users, documents, quizzes, questions, attempts and answers.
- Extracted text is capped at 250,000 characters.
- The configured PDF upload limit is 500 MB; hosting proxies may use a lower
  request limit.
- Uploaded PDFs, the virtual environment, `.env` and `instance/padhai.db`
  should not be committed.

## Deployment

Set `SECRET_KEY` and use an appropriate persistent `UPLOAD_FOLDER` and SQLite
database location. The included development command is not intended for
production. Configure a production WSGI server and proxy limits as appropriate.
On Render, `render.yaml` mounts a persistent disk at `/var/data` and stores both
the SQLite database and uploaded PDFs there. Uploads and generated records will
then survive application restarts instead of disappearing with the container
filesystem.
