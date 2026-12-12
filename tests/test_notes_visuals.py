import pymupdf as fitz
from xml.etree import ElementTree
from ai.pdf_processor import extract_pdf_text
from ai.summarizer import generate_summary, markdown_to_safe_html
from ai.visualizer import create_topic_diagram


def test_notes_are_comprehensive_topicwise_and_pointwise():
    text = (
        "UNIT 1 DIGITAL SYSTEMS\n"
        "A digital system represents information using discrete values. Binary numbers use two symbols zero and one. "
        "A logic gate performs a Boolean operation on one or more inputs.\n"
        "1.1 HALF ADDER\n"
        "A half adder is a combinational circuit that adds two one-bit binary numbers. "
        "The sum output is generated using an XOR gate. The carry output is generated using an AND gate. "
        "Example: Let A=1 and B=1. The sum is zero and carry is one.\n"
        "1.2 FULL ADDER\n"
        "A full adder adds three input bits including carry input. It produces sum and carry output. "
        "The full adder can be constructed using two half adders and an OR gate."
    )
    notes = generate_summary(text, "Digital Electronics")
    assert "Topic explanation" in notes
    assert "Key terms" in notes
    assert "HALF ADDER" in notes
    assert "FULL ADDER" in notes
    assert notes.count("![Topic diagram") >= 2
    assert notes.count("A digital system represents") == 1
    assert notes.index("A digital system represents") < notes.index("A half adder") < notes.index("A full adder")
    html = markdown_to_safe_html(notes.replace("/documents/TOPIC_DIAGRAM_ID/", "/documents/1/"))
    assert "<h2>" in html and "<ul>" in html and "<li>" in html
    assert "<figure" in html and "<img" in html


def test_pdf_text_extraction_uses_reading_order(tmp_path):
    pdf = fitz.open()
    page = pdf.new_page()
    page.insert_text((200, 100), "Second line in reading order.")
    page.insert_text((50, 50), "First line in reading order.")
    path = tmp_path / "reading-order.pdf"
    pdf.save(path)
    pdf.close()

    extracted = extract_pdf_text(str(path))
    assert extracted.index("First line") < extracted.index("Second line")


def test_scanned_pdf_uses_offline_ocr(tmp_path):
    source_pdf = fitz.open()
    source_page = source_pdf.new_page(width=612, height=180)
    source_page.insert_text((36, 100), "Offline OCR can read study notes", fontsize=32)
    image = source_page.get_pixmap(matrix=fitz.Matrix(3, 3), alpha=False).tobytes("png")
    source_pdf.close()

    scanned_pdf = fitz.open()
    scanned_pdf.new_page(width=612, height=180).insert_image(
        fitz.Rect(0, 0, 612, 180), stream=image
    )
    path = tmp_path / "scanned-notes.pdf"
    scanned_pdf.save(path)
    scanned_pdf.close()

    extracted = extract_pdf_text(str(path))
    assert "Offline OCR" in extracted


def test_topic_diagram_is_valid_svg_markup():
    svg = create_topic_diagram("A full adder is a combinational circuit. A half adder adds two bits.", "Half Adder")
    assert svg.startswith("<svg")
    assert "Half Adder" in svg
    assert "full" in svg.lower()
    assert "reading order" in svg
    ElementTree.fromstring(svg)
    assert svg != create_topic_diagram("A diode allows current to flow in one direction.", "Diode")
