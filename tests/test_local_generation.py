from ai.summarizer import generate_summary
from ai.quiz_generator import evaluate_answer, generate_questions, normalize_answer_letter

SAMPLE_TEXT = (
    "A semiconductor is a material whose electrical conductivity lies between "
    "a conductor and an insulator. Silicon is widely used in semiconductor "
    "devices because its properties can be controlled by doping. Doping is "
    "the process of adding a small amount of impurity to a pure semiconductor. "
    "A diode is a semiconductor device that allows current to flow mainly in "
    "one direction. A transistor is used for switching and amplification in "
    "electronic circuits. The p-n junction is formed by joining p-type and "
    "n-type semiconductor materials."
)


def test_summary_is_generated_without_api():
    summary = generate_summary(SAMPLE_TEXT, "Semiconductors")
    assert "Semiconductors" in summary
    assert "Topic explanation" in summary
    assert "Silicon" in summary or "semiconductor" in summary.lower()


def test_quiz_questions_are_source_grounded():
    questions = generate_questions(SAMPLE_TEXT, "semiconductor", "Medium", 3)
    assert len(questions) >= 1
    for question in questions:
        assert question["answer"] in {"A", "B", "C", "D"}
        assert set(question["options"]) == {"A", "B", "C", "D"}
        assert question["options"][question["answer"]] in SAMPLE_TEXT


def test_quiz_rejects_empty_text():
    try:
        generate_questions("", "semiconductor")
    except ValueError as exc:
        assert "No extracted" in str(exc)
    else:
        raise AssertionError("Expected ValueError for empty source text")


def test_answer_evaluation_requires_a_valid_matching_choice():
    assert normalize_answer_letter(" b ") == "B"
    assert normalize_answer_letter("X") == ""
    assert evaluate_answer("A", "A") is True
    assert evaluate_answer("a", "A") is True
    assert evaluate_answer("", "A") is False
    assert evaluate_answer("B", "A") is False
