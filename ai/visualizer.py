"""Create offline SVG concept maps for an individual source-derived topic."""
import html
from ai.summarizer import _keywords, split_sentences


def create_topic_diagram(text: str, subject: str) -> str:
    terms = []
    for sentence in split_sentences(text):
        for term in _keywords(sentence, 2):
            if term.casefold() not in {existing.casefold() for existing in terms}:
                terms.append(term)
            if len(terms) == 6:
                break
        if len(terms) == 6:
            break
    if len(terms) < 3:
        for term in _keywords(text, 6):
            if term.casefold() not in {existing.casefold() for existing in terms}:
                terms.append(term)
    if not terms:
        terms = [subject or "Study topic"]

    width, height = 900, 440
    title = html.escape(subject[:58], quote=True)
    palette = ["#0f766e", "#147d91", "#2f7f9d", "#168b83", "#3b8c75", "#2c718a"]
    seed = sum(ord(char) for char in subject)
    shift = seed % len(palette)
    palette = palette[shift:] + palette[:shift]
    positions = [(60, 170), (340, 170), (620, 170),
                 (620, 295), (340, 295), (60, 295)]
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-label="Key ideas for {title}">',
             '<defs><linearGradient id="map-bg" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#f0fdfa"/><stop offset="1" stop-color="#eff6ff"/></linearGradient><filter id="map-shadow" x="-20%" y="-20%" width="140%" height="150%"><feDropShadow dx="0" dy="5" stdDeviation="7" flood-color="#164e63" flood-opacity=".12"/></filter></defs>',
             '<rect width="900" height="440" rx="26" fill="url(#map-bg)"/>',
             '<text x="42" y="45" font-family="Arial,sans-serif" font-size="12" font-weight="700" letter-spacing="2" fill="#0f766e">IDEAS FROM THIS TOPIC</text>',
             f'<text x="42" y="84" font-family="Arial,sans-serif" font-size="25" font-weight="700" fill="#123344">{title}</text>',
             '<text x="42" y="112" font-family="Arial,sans-serif" font-size="13" fill="#647b86">Source terms shown in reading order</text>']
    for index in range(len(terms) - 1):
        x1, y1 = positions[index]
        x2, y2 = positions[index + 1]
        start_x = x1 + (220 if x2 > x1 else 0)
        end_x = x2 + (220 if x2 > x1 else 0)
        start_y, end_y = y1 + 43, y2 + 43
        if y1 == y2:
            start_x = x1 + 220
            end_x = x2
        else:
            start_x = x1 + 110
            end_x = x2 + 110
        parts.append(f'<path d="M {start_x} {start_y} C {start_x} {start_y + 25}, {end_x} {end_y - 25}, {end_x} {end_y}" fill="none" stroke="#9bbdbd" stroke-width="3" stroke-linecap="round"/>')
    for index, term in enumerate(terms):
        x, y = positions[index]
        color = palette[index % len(palette)]
        label = html.escape(term[:22], quote=True)
        parts.append(f'<rect x="{x}" y="{y}" width="220" height="86" rx="16" fill="white" stroke="#d8e9e8" filter="url(#map-shadow)"/>')
        parts.append(f'<circle cx="{x + 25}" cy="{y + 26}" r="13" fill="{color}"/>')
        parts.append(f'<text x="{x + 25}" y="{y + 30}" text-anchor="middle" font-family="Arial,sans-serif" font-size="10" font-weight="700" fill="white">{index + 1}</text>')
        parts.append(f'<text x="{x + 20}" y="{y + 62}" font-family="Arial,sans-serif" font-size="16" font-weight="700" fill="#183b4a">{label}</text>')
    parts.append('<text x="42" y="420" font-family="Arial,sans-serif" font-size="11" fill="#718792">A visual index of vocabulary detected in this PDF section, not an AI-inferred relationship map.</text>')
    parts.append('</svg>')
    return "".join(parts)
