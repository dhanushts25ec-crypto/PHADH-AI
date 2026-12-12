"""Comprehensive offline study notes built from the complete extracted PDF text.

No hosted model is used. The generator preserves source statements, groups them
under detected topic headings, and adds revision structure without inventing
facts or examples that are absent from the PDF.
"""
import html
import re
from collections import Counter

STOP_WORDS = set("""a an and are as at be been being but by can could did do does for from had has have he her his in into is it its may might more most of on or our such that the their them there these they this those to was were when where which while who will with would you your also than then one two three four five figure fig table chapter section using used use based known called consists between across through under over into""".split())


def _normalise(text: str) -> str:
    text = (text or "").replace("\x00", " ").replace("\r", "\n")
    text = re.sub(r"[\t ]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def clean_text(text: str) -> str:
    return re.sub(r"\s+", " ", _normalise(text)).strip()


def split_sentences(text):
    text = clean_text(text)
    raw = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9(])|\n+", text)
    return [re.sub(r"\s+", " ", s).strip(" •-\t") for s in raw
            if 28 <= len(s.strip()) <= 900]


def _keywords(text, limit=12):
    words = re.findall(r"\b[A-Za-z][A-Za-z0-9-]{2,}\b", text or "")
    counts = Counter(w.lower() for w in words if w.lower() not in STOP_WORDS)
    original = {}
    for word in words:
        original.setdefault(word.lower(), word)
    return [original[w] for w, _ in counts.most_common(limit)]


def _keywords_in_source_order(text, limit=8):
    terms = _keywords(text, limit)
    positions = {term.lower(): (text or "").lower().find(term.lower()) for term in terms}
    return sorted(terms, key=lambda term: positions[term.lower()])


def _is_heading(line):
    s = line.strip()
    if not s or len(s) > 110:
        return False
    if re.match(r"^(chapter|unit|module|part|topic|section)\s+[\w.-]+", s, re.I):
        return True
    if re.match(r"^\d+(?:\.\d+){0,4}\s+[A-Z][A-Z0-9 /&(),-]{2,}$", s):
        return True
    letters = re.sub(r"[^A-Za-z]", "", s)
    return len(letters) >= 5 and s.isupper() and len(s.split()) <= 12


def _build_sections(raw_text, subject):
    """Use PDF headings when present; otherwise split the source into topic blocks."""
    lines = [re.sub(r"\s+", " ", x).strip(" •\t") for x in _normalise(raw_text).splitlines()]
    sections, current_title, current_lines = [], subject, []
    found_heading = False
    for line in lines:
        if not line:
            continue
        if _is_heading(line):
            found_heading = True
            if current_lines:
                sections.append((current_title, " ".join(current_lines)))
            current_title, current_lines = line, []
        else:
            current_lines.append(line)
    if current_lines:
        sections.append((current_title, " ".join(current_lines)))

    # PDFs often extract without line breaks. Preserve all content by making
    # manageable topic blocks instead of returning only a short summary.
    if not found_heading or len(sections) <= 1:
        sentences = split_sentences(raw_text)
        sections = []
        chunk_size = 7
        for i in range(0, len(sentences), chunk_size):
            chunk = sentences[i:i + chunk_size]
            title_terms = _keywords(" ".join(chunk), 3)
            title = " / ".join(title_terms[:2]) if title_terms else f"Study section {i // chunk_size + 1}"
            sections.append((title, " ".join(chunk)))
    cleaned = []
    for title, body in sections:
        body = clean_text(body)
        if len(body) >= 35:
            cleaned.append((title[:110], body))
    return cleaned


def generate_summary(text: str, subject: str = "Study material", max_sentences: int = 10) -> str:
    if not text or not text.strip():
        raise ValueError("No extracted study text is available.")

    sections = _build_sections(text, subject)
    if not sections:
        raise ValueError("The PDF text is too fragmented to create useful notes. Try a clearer, text-based PDF.")

    lines = [f"# {subject}: Study Notes", "",
             "> Topics and explanations follow the reading order of the uploaded PDF. Source information is shown once; consult the original for exact figures, equations, and page layout.", "",
             "## Contents"]
    for idx, (title, _) in enumerate(sections, 1):
        lines.append(f"- {idx}. {title}")

    for idx, (title, body) in enumerate(sections, 1):
        sentences = split_sentences(body)
        if not sentences:
            sentences = [body]
        terms = _keywords_in_source_order(body)
        lines += ["", f"## Topic {idx}: {title}", "",
                  f"![Topic diagram: {title}](/documents/TOPIC_DIAGRAM_ID/topic-diagram.svg?topic={idx})", "",
                  "### Topic explanation"]
        for start in range(0, len(sentences), 2):
            lines.append(" ".join(sentences[start:start + 2]))
            lines.append("")
        lines += ["### Key terms"]
        lines.append("- " + (", ".join(terms) if terms else "No distinct terms could be identified in this section."))
        lines.append("")

    lines += ["## Self-check", 
              "- Can you explain the main idea of each topic without looking at the notes?",
              "- Can you define the key terms in your own words?",
              "- Can you reproduce the steps, derivations, formulas or circuit operations shown in the PDF?",
              "- Can you work through examples included in the source material?"]
    return "\n".join(lines)


def markdown_to_safe_html(markdown_text: str) -> str:
    """Render the small Markdown subset used by generated notes safely."""
    output, in_list = [], False
    image_re = re.compile(r"^!\[([^\]]*)\]\(([^)]+)\)$")
    for raw in (markdown_text or "").splitlines():
        line = raw.strip()
        if not line:
            if in_list:
                output.append("</ul>")
                in_list = False
            continue
        image_match = image_re.match(line)
        if image_match:
            if in_list:
                output.append("</ul>")
                in_list = False
            alt, url = image_match.groups()
            # Only allow same-origin relative application paths.
            if url.startswith("/documents/") and ".." not in url:
                output.append(f'<figure class="topic-note-figure"><img src="{html.escape(url, quote=True)}" alt="{html.escape(alt, quote=True)}"><figcaption>{html.escape(alt)}</figcaption></figure>')
            continue
        if line.startswith(("### ", "## ", "# ")):
            if in_list:
                output.append("</ul>")
                in_list = False
            level = 3 if line.startswith("### ") else (2 if line.startswith("## ") else 1)
            output.append(f"<h{level}>{_inline(line[level+1:])}</h{level}>")
        elif line.startswith("- "):
            if not in_list:
                output.append("<ul>")
                in_list = True
            output.append(f"<li>{_inline(line[2:])}</li>")
        elif line.startswith("> "):
            if in_list:
                output.append("</ul>")
                in_list = False
            output.append(f"<blockquote>{_inline(line[2:])}</blockquote>")
        else:
            if in_list:
                output.append("</ul>")
                in_list = False
            output.append(f"<p>{_inline(line)}</p>")
    if in_list:
        output.append("</ul>")
    return "\n".join(output)


def _inline(value):
    safe = html.escape(value, quote=True)
    safe = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", safe)
    safe = re.sub(r"\*(.+?)\*", r"<em>\1</em>", safe)
    return safe
