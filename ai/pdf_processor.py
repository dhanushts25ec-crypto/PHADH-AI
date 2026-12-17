from functools import lru_cache
import logging
from pathlib import Path
import pymupdf as fitz

logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def _get_ocr_engine():
    try:
        from rapidocr_onnxruntime import RapidOCR
    except ImportError:
        try:
            from rapidocr import RapidOCR
        except ImportError as exc:
            raise RuntimeError(
                "Offline OCR is unavailable because the RapidOCR package is not installed."
            ) from exc

    return RapidOCR()


def _ocr_page(page, engine) -> str:
    page_size = max(page.rect.width, page.rect.height)
    scale = min(2.0, 2000 / page_size) if page_size else 2.0
    pixmap = page.get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False)
    engine_output = engine(pixmap.tobytes("png"))
    if hasattr(engine_output, "boxes") and hasattr(engine_output, "txts"):
        if len(engine_output.boxes) == 0 or len(engine_output.txts) == 0:
            return ""
        result = [
            (box, text)
            for box, text in zip(engine_output.boxes, engine_output.txts)
            if text and str(text).strip()
        ]
    else:
        result, _ = engine_output
    if not result:
        return ""

    detections = []
    for item in result:
        text = item[1].strip()
        if not text:
            continue
        x_values = [point[0] for point in item[0]]
        y_values = [point[1] for point in item[0]]
        detections.append({
            "text": text,
            "left": min(x_values),
            "top": min(y_values),
            "bottom": max(y_values),
            "center_y": (min(y_values) + max(y_values)) / 2,
        })

    detections.sort(key=lambda item: item["center_y"])
    lines = []
    for detection in detections:
        if lines:
            line = lines[-1]
            overlap = min(line["bottom"], detection["bottom"]) - max(line["top"], detection["top"])
            min_height = min(
                line["bottom"] - line["top"],
                detection["bottom"] - detection["top"],
            )
            if overlap > min_height * 0.25:
                line["detections"].append(detection)
                line["top"] = min(line["top"], detection["top"])
                line["bottom"] = max(line["bottom"], detection["bottom"])
                continue
        lines.append({
            "top": detection["top"],
            "bottom": detection["bottom"],
            "detections": [detection],
        })

    return "\n".join(
        " ".join(item["text"] for item in sorted(line["detections"], key=lambda item: item["left"]))
        for line in lines
    )


def extract_pdf_text(file_path: str, max_chars: int = 250000) -> str:
    path = Path(file_path)
    if not path.is_file():
        raise FileNotFoundError(f"PDF file not found: {path}")
    try:
        with fitz.open(path) as pdf:
            if pdf.is_encrypted:
                raise ValueError("This PDF is password-protected.")
            pages = []
            text_length = 0
            ocr_engine = None
            ocr_unavailable = False
            for page in pdf:
                page_text = page.get_text("text", sort=True).strip()
                if not page_text and not ocr_unavailable:
                    if ocr_engine is None:
                        try:
                            ocr_engine = _get_ocr_engine()
                        except Exception:
                            logger.exception("Could not initialize offline OCR")
                            ocr_unavailable = True
                    if ocr_engine is not None:
                        try:
                            page_text = _ocr_page(page, ocr_engine).strip()
                        except Exception:
                            logger.exception("Offline OCR failed on PDF page %s", page.number + 1)
                if not page_text:
                    continue
                separator = "\n\n" if pages else ""
                available = max_chars - text_length - len(separator)
                if available <= 0:
                    break
                page_text = page_text[:available]
                pages.append(page_text)
                text_length += len(separator) + len(page_text)
                if text_length >= max_chars:
                    break
        text = "\n\n".join(pages).strip()
        return text
    except (fitz.FileDataError, RuntimeError) as exc:
        raise ValueError(f"Could not read PDF: {exc}") from exc
