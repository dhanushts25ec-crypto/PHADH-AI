"""Generate source-grounded MCQs locally, without a cloud AI service.

Questions use sentence-comprehension and keyword-completion templates. The
correct option is always a phrase or statement taken from the PDF text.
"""
import random
import re
from collections import Counter

STOP_WORDS = {
    "about", "after", "again", "also", "among", "because", "been", "being",
    "between", "both", "could", "does", "during", "each", "from", "have",
    "into", "more", "most", "other", "over", "same", "should", "some",
    "such", "than", "that", "their", "them", "then", "there", "these",
    "they", "this", "those", "through", "under", "very", "were", "what",
    "when", "where", "which", "while", "with", "would", "your", "the",
    "and", "for", "are", "was", "were", "has", "had", "its", "his",
    "her", "you", "she", "him", "who", "why", "how", "can", "may",
    "not", "but", "all", "any", "one", "two", "per", "use", "used",
    "using", "from", "will", "into", "out", "the", "a", "an", "of",
    "to", "in", "on", "is", "it", "as", "by", "or", "be", "at",
}


def normalize_answer_letter(answer):
    """Return a valid answer letter, or an empty string for unanswered/invalid input."""
    if not isinstance(answer, str):
        return ""
    letter = answer.strip().upper()
    return letter if letter in {"A", "B", "C", "D"} else ""


def evaluate_answer(selected_answer, correct_answer):
    """Evaluate a submitted MCQ choice without treating an absent answer as correct."""
    selected = normalize_answer_letter(selected_answer)
    correct = normalize_answer_letter(correct_answer)
    return bool(selected and correct and selected == correct)


def _split_sentences(text):
    cleaned = re.sub(r"\s+", " ", text or "").strip()
    return [s.strip(" -•") for s in re.split(r"(?<=[.!?])\s+", cleaned)
            if 45 <= len(s.strip()) <= 320]


def _terms(text):
    candidates = re.findall(r"\b[A-Za-z][A-Za-z0-9-]{3,}\b", text)
    counts = Counter(w.lower() for w in candidates if w.lower() not in STOP_WORDS)
    # Keep readable original spellings while ranking by occurrence.
    originals = {}
    for word in candidates:
        originals.setdefault(word.lower(), word)
    return [originals[key] for key, _ in counts.most_common()]


def _topic_filter(sentences, topic):
    topic_words = [w.lower() for w in re.findall(r"[A-Za-z0-9]+", topic) if len(w) > 2]
    if not topic_words:
        return sentences
    matched = [s for s in sentences if any(w in s.lower() for w in topic_words)]
    return matched or sentences


def generate_questions(text, topic, difficulty="Medium", number_of_questions=5):
    if not text or not text.strip():
        raise ValueError("No extracted study text is available.")
    if not topic or difficulty not in {"Easy", "Medium", "Hard"}:
        raise ValueError("Provide a topic and valid difficulty.")
    if not isinstance(number_of_questions, int) or not 1 <= number_of_questions <= 50:
        raise ValueError("Question count must be between 1 and 50.")

    all_sentences = _split_sentences(text)
    sentences = _topic_filter(all_sentences, topic)
    if not sentences:
        raise ValueError("Not enough readable sentences in this PDF to create a quiz. Try a text-based PDF or another topic.")

    all_terms = _terms(text)
    if len(sentences) < 2:
        raise ValueError("At least two informative sentences are needed to create answer choices. Upload a longer PDF section.")

    # Prefer question sentences that include a repeated, meaningful concept.
    term_counts = Counter(w.lower() for w in re.findall(r"\b[A-Za-z][A-Za-z0-9-]{3,}\b", text)
                          if w.lower() not in STOP_WORDS)
    ranked = sorted(sentences, key=lambda s: sum(term_counts[w.lower()] for w in _terms(s)[:8]), reverse=True)
    pool = ranked[:min(len(ranked), max(number_of_questions * 5, number_of_questions))]
    random.Random(f"{topic}|{difficulty}|{len(text)}").shuffle(pool)

    result = []
    used = set()
    for sentence in pool:
        if len(result) >= number_of_questions:
            break
        normalized = sentence.lower()
        if normalized in used:
            continue
        used.add(normalized)

        # Build options from distinct source sentences. This keeps all choices
        # grounded in the document and avoids inventing factual distractors.
        used_correct_answers = [
            question["options"][question["answer"]]
            for question in result
        ]
        distractors = [
            s for s in all_sentences
            if s.lower() != normalized
            and s not in used_correct_answers
        ]
        if len(distractors) < 3:
            continue
        distractors = sorted(distractors, key=lambda s: abs(len(s) - len(sentence)))[:max(3, min(8, len(distractors)))]
        random.Random(f"{sentence}|{topic}").shuffle(distractors)
        choices = [sentence] + distractors[:3]
        random.Random(f"{topic}|{sentence}|{difficulty}").shuffle(choices)
        letters = "ABCD"
        options = {letter: choice for letter, choice in zip(letters, choices)}
        answer = letters[choices.index(sentence)]

        if difficulty == "Easy":
            prompt = f"Which statement from the PDF is related to {topic}?"
        elif difficulty == "Hard":
            prompt = f"Which of the following statements is supported by the PDF about {topic}?"
        else:
            prompt = f"According to the PDF, which statement about {topic} is correct?"

        result.append({
            "topic": topic,
            "question": prompt,
            "options": options,
            "answer": answer,
            "explanation": f"The correct statement is taken directly from the uploaded PDF: {sentence}",
            "difficulty": difficulty,
        })

    if not result:
        raise ValueError("Could not create enough distinct questions from this topic. Try a broader topic or upload a PDF with more explanatory text.")
    return result
