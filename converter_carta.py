import re
from pathlib import Path
from weasyprint import HTML

CSS = """
@page {
    size: A4;
    margin: 2.5cm 2.5cm 2.5cm 2.5cm;
}

body {
    font-family: 'Georgia', 'Times New Roman', serif;
    font-size: 11pt;
    line-height: 1.65;
    color: #2c2c2c;
}

.header-name {
    font-family: 'Helvetica', 'Arial', sans-serif;
    font-size: 22pt;
    font-weight: bold;
    color: #1a1a2e;
    letter-spacing: 1px;
    margin-bottom: 2pt;
    border-bottom: 3px solid #16213e;
    padding-bottom: 8pt;
}

.header-contact {
    font-family: 'Helvetica', 'Arial', sans-serif;
    font-size: 9pt;
    color: #555555;
    margin-top: 4pt;
    margin-bottom: 18pt;
    line-height: 1.5;
}

.header-contact a {
    color: #0f4c75;
    text-decoration: none;
}

.header-contact a:hover {
    text-decoration: underline;
}

.date-line {
    font-family: 'Helvetica', 'Arial', sans-serif;
    font-size: 10pt;
    color: #666666;
    margin-bottom: 14pt;
}

.greeting {
    font-size: 11pt;
    margin-bottom: 12pt;
    margin-top: 0;
}

.body-paragraph {
    text-align: justify;
    margin-bottom: 10pt;
    text-indent: 1.5em;
}

.body-paragraph:first-of-type {
    text-indent: 0;
}

.closing-block {
    margin-top: 18pt;
    line-height: 1.8;
}

.signature-line {
    font-weight: bold;
    font-family: 'Helvetica', 'Arial', sans-serif;
    font-size: 11pt;
    color: #1a1a2e;
    margin-top: 6pt;
}

.accent-bar {
    width: 60px;
    height: 3px;
    background: linear-gradient(to right, #16213e, #0f4c75);
    margin-top: 20pt;
    margin-bottom: 20pt;
    border: none;
}
"""


def boldify(text: str) -> str:
    return re.sub(r"\*\*(.*?)\*\*", r"<b>\1</b>", text)


def linkify(text: str) -> str:
    def replacer(match):
        url = match.group(0)
        if url.startswith("in/"):
            href = f"https://www.linkedin.com/{url}"
        elif url.startswith("http"):
            href = url
        else:
            href = f"https://{url}"
        return f'<a href="{href}">{url}</a>'

    return re.sub(
        r'https?://[\w\-./#?&=]+|github\.com/[\w\-./#]+|in/[\w\-]+',
        replacer,
        text,
    )


def parse_contact_line(line: str) -> str:
    parts = [p.strip() for p in line.split("|")]
    html_parts = []
    for part in parts:
        if "@" in part:
            html_parts.append(
                f'<a href="mailto:{part}">{part}</a>'
            )
        elif re.match(r"\+?\d[\d\s\-+]+", part) and len(part) > 6:
            html_parts.append(part)
        else:
            html_parts.append(part)
    return ' <span style="color:#bbb;">&#124;</span> '.join(html_parts)


def parse_carta_markdown(content: str) -> str:
    lines = content.split("\n")
    html_parts = []
    i = 0

    while i < len(lines):
        line = lines[i].rstrip()
        stripped = line.strip()

        if not stripped or stripped == "```":
            i += 1
            continue

        if line.startswith("# ") and not line.startswith("## "):
            name = boldify(stripped.lstrip("# "))
            html_parts.append(f'<div class="header-name">{name}</div>')
            i += 1
            next_i = i
            contact_parts = []
            while next_i < len(lines):
                next_line = lines[next_i].strip()
                if not next_line:
                    next_i += 1
                    continue
                if "|" in next_line and any(
                    kw in next_line.lower()
                    for kw in ["@", "outlook", "gmail", "hotmail", "yahoo", "+55", "+1", "github", "linkedin", "http"]
                ):
                    contact_parts.append(parse_contact_line(next_line))
                    next_i += 1
                elif next_line.startswith("- ") and any(
                    kw in next_line.lower()
                    for kw in ["linkedin", "github", "http", "portfolio", "in/"]
                ):
                    link_text = next_line.lstrip("- ").strip()
                    contact_parts.append(linkify(link_text))
                    next_i += 1
                elif next_line.startswith("http") or next_line.startswith("github.com") or next_line.startswith("in/"):
                    contact_parts.append(linkify(next_line))
                    next_i += 1
                else:
                    break

            if contact_parts:
                html_parts.append(
                    f'<div class="header-contact">{" &nbsp;|&nbsp; ".join(contact_parts)}</div>'
                )
                i = next_i
            continue

        if re.match(r"^\w+.*,\s*\w+\s*—\s*\d", stripped) or re.match(
            r".*\d{1,2}\s+de\s+\w+.*\d{4}", stripped, re.IGNORECASE
        ):
            html_parts.append(f'<p class="date-line">{boldify(stripped)}</p>')
            i += 1
            continue

        if stripped.lower().startswith("prezado") or stripped.lower().startswith("cara") or stripped.lower().startswith("estimado"):
            html_parts.append(f'<p class="greeting">{boldify(stripped)}</p>')
            i += 1
            continue

        if any(stripped.lower().startswith(farewell) for farewell in [
            "atenciosamente", "cordialmente", "saudações", "respeitosamente",
            "agradeço", "fico à disposição", "fico a disposição",
        ]):
            html_parts.append(f'<div class="closing-block">')
            html_parts.append(f'<p style="margin:0;">{boldify(stripped)}</p>')
            i += 1
            sig_lines = []
            while i < len(lines):
                sig_line = lines[i].strip()
                if not sig_line:
                    i += 1
                    continue
                sig_lines.append(boldify(sig_line))
                i += 1
            if sig_lines:
                html_parts.append(
                    f'<p class="signature-line">{"<br>".join(sig_lines)}</p>'
                )
            html_parts.append(f'</div>')
            continue

        if line.startswith("## ") or line.startswith("### "):
            html_parts.append(f'<div class="accent-bar"></div>')
            html_parts.append(f'<p>{boldify(stripped.lstrip("# "))}</p>')
            i += 1
            continue

        html_parts.append(f'<p class="body-paragraph">{linkify(boldify(stripped))}</p>')
        i += 1

    return "\n".join(html_parts)


def _build_html(html_body: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <style>
    {CSS}
    </style>
</head>
<body>
    {html_body}
</body>
</html>"""


def convert_carta_to_pdf(md_path: str, pdf_path: str):
    content = Path(md_path).read_text(encoding="utf-8")
    html_body = parse_carta_markdown(content)
    HTML(string=_build_html(html_body)).write_pdf(pdf_path)
    print(f"PDF da carta gerado: {pdf_path}")


def convert_carta_content_to_pdf(content: str, pdf_path: str):
    html_body = parse_carta_markdown(content)
    HTML(string=_build_html(html_body)).write_pdf(pdf_path)
    print(f"PDF da carta gerado: {pdf_path}")
