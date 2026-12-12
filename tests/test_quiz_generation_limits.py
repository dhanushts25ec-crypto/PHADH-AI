import pytest
from ai.quiz_generator import generate_questions


def sample_text(count=65):
    concepts = [
        "A half adder is a digital circuit that adds two single binary digits and produces sum and carry outputs.",
        "A full adder is a combinational circuit that adds three binary input bits and produces sum and carry outputs.",
        "A binary subtractor is a digital circuit that subtracts one binary number from another using logic gates.",
        "A multiplexer selects one input from several data inputs according to the binary select lines.",
        "A decoder converts a binary input code into a corresponding active output line in a digital system.",
    ]
    return " ".join(concepts[i % len(concepts)] + f" Example number {i + 1} demonstrates this circuit operation." for i in range(count))


def test_generator_accepts_50_question_limit():
    questions = generate_questions(sample_text(), "digital circuit", "Medium", 50)
    assert 1 <= len(questions) <= 50
    assert len(questions) == 50


@pytest.mark.parametrize("count", [0, 51])
def test_generator_rejects_counts_outside_limit(count):
    with pytest.raises(ValueError, match="between 1 and 50"):
        generate_questions(sample_text(), "digital circuit", "Medium", count)
