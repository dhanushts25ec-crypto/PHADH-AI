PHADH - Offline PDF Learning MVP
=================================

PHADH extracts text from uploaded PDFs and creates study notes and practice
MCQs locally with Python. It does not use Gemini, Google AI Studio, external
AI APIs, API keys, or API billing.

SETUP (Windows PowerShell)
--------------------------
1. Open this PHADH folder in VS Code.
2. Create a virtual environment:
      python -m venv venv
3. Activate it:
      .\venv\Scripts\Activate.ps1
   If PowerShell blocks activation, use Command Prompt instead:
      venv\Scripts\activate.bat
4. Install packages:
      python -m pip install --upgrade pip
      python -m pip install -r requirements.txt
5. Open .env and change SECRET_KEY to a long random value.
6. Run the application:
      python app.py
7. Open http://127.0.0.1:5000
8. Run tests:
      python -m pytest -q

HOW LOCAL GENERATION WORKS
--------------------------
- PyMuPDF extracts selectable text from the PDF.
- The notes generator ranks and selects informative source sentences.
- The quiz generator creates sentence-comprehension MCQs using statements
  extracted from the uploaded document as answer choices.
- SQLite stores users, documents, quizzes, questions, attempts and answers.

LIMITATIONS
-----------
- This is a deterministic, extractive/rule-based learning tool, not a large
  language model. It does not reason beyond the uploaded PDF.
- Question quality depends on the PDF's text quality and the number of
  distinct informative sentences available for the chosen topic.
- Scanned/image-only PDFs are processed with offline OCR. OCR can misread
  handwriting, low-resolution scans, unusual layouts, and non-English text;
  review extracted notes against the original PDF.
- Difficulty currently changes question framing, not a learned estimate of
  conceptual complexity.
- Uploaded PDFs are limited to 500 MB. Text extraction is capped at 250,000
  characters; PDFs above that text size are still accepted but only the first
  250,000 extracted characters are used for notes and quizzes. A deployment
  proxy or hosting platform may impose its own lower request-size limit.
- This is a hackathon MVP, not a production-hardened application.

SECURITY
--------
- .env contains only local Flask settings; no API credentials are needed.
- Never commit .env, uploaded PDFs, the virtual environment, or the database.
- Use a strong SECRET_KEY before deployment.

DASHBOARD ANALYTICS UPDATE
--------------------------
The dashboard now calculates analytics from the student's saved SQLite data:
- Average score and best score are calculated from completed quiz attempts.
- Performance trend uses the latest 10 quiz attempts.
- Subject analysis groups attempts by the subject of the uploaded PDF.
- Topic analysis groups attempts by quiz topic.
- Weekly activity records PDF uploads, note generation, quiz generation and
  completed quiz attempts through the StudyActivity table.
- Learning level is a simple score band: below 60 Beginner, 60-79.9
  Intermediate, and 80 or above Advanced. It is a progress indicator, not a
  formal assessment.

The new StudyActivity table is created automatically by SQLAlchemy when the
application starts. Existing users and quiz records are retained. Existing
quiz/attempt timestamps were already stored by the original project.

Charts use Chart.js from its CDN when internet access is available. A small
native-canvas fallback is included so the graphs still render without the CDN.
The dashboard's data and calculations remain local in SQLite either way.

STRUCTURED STUDY NOTES AND TOPIC VISUALS
---------------------------------------
- Study notes are organised into overview, important points, definitions,
  working/process notes, key terms and a quick-revision checklist.
- The notes page renders headings and bullet points as formatted HTML.
- A topic concept-map SVG is generated locally from keywords in the PDF.
- This is a source-keyword visualisation, not an AI-generated photograph or
  an exact recreation of circuit diagrams. Always refer to the original PDF
  for exact figures, circuit layouts and equations.


COMPREHENSIVE TOPIC NOTES (UPDATED)
-----------------------------------
- Notes are now organised into detected PDF topics/headings.
- Each topic includes a detailed explanation using the readable source sentences,
  point-wise important information, key terms, and examples/applications when
  examples are identifiable in the PDF.
- Each topic section receives its own local SVG concept map based on keywords
  from that section, rather than one diagram for the entire subject.
- PDF text extraction limit is 250,000 characters (subject to the upload limit).
- The offline generator does not invent missing explanations or worked examples.
  If the PDF does not contain an example, it tells the student to consult the
  original PDF. Exact page count depends on the source text and print layout.
