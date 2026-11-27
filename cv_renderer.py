from __future__ import annotations

import html
from pathlib import Path
from typing import Iterable

from weasyprint import HTML

from cv_models import Bullet, CertificationItem, EducationItem, ExperienceItem, ProjectItem, Resume

CSS = """
@page {
    size: A4;
    margin: 12mm 15mm;
}

:root {
    --ink: #111111;
    --muted: #4a4a4a;
    --line: #d8d8d8;
}

* {
    box-sizing: border-box;
}

body {
    font-family: 'Helvetica Neue', Arial, sans-serif;
    font-size: 9.2pt;
    line-height: 1.35;
    color: var(--ink);
    margin: 0;
    padding: 0;
}

main {
    max-width: 210mm;
    margin: 0 auto;
}

header {
    padding-bottom: 6mm;
    border-bottom: 1px solid var(--line);
    margin-bottom: 5mm;
}

h1 {
    font-size: 18pt;
    font-weight: 700;
    margin: 0 0 2mm;
    letter-spacing: 0.2px;
}

.role {
    font-size: 10pt;
    color: var(--muted);
    margin: 0 0 2mm;
    font-weight: 500;
}

h2 {
    font-size: 10.5pt;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.6px;
    margin: 0 0 2mm;
    color: var(--ink);
}

h3 {
    font-size: 9.7pt;
    font-weight: 700;
    margin: 0 0 1mm;
}

p {
    margin: 0 0 1.5mm;
}

ul {
    margin: 0 0 2mm;
    padding-left: 5mm;
}

li {
    margin-bottom: 1mm;
}

.contact-list {
    color var(--muted);
    font-size: 8.6pt;
    margin: 0;
    padding: 0;
    list-style: none;
    
}

.contact-list li {
    margin: 0 0 1mm;
}

.contact-list a {
    color: var(--muted);
    text-decoration: underline;
}

.contact-list a[href^="mailto:"] {
    color: var(--muted);
}

.summary {
    font-size: 9.2pt;
    color: var(--ink);
    text-align: justify;
}

.section {
    margin-bottom: 4mm;
}

.section-header {
    border-bottom: 1px solid var(--line);
    padding-bottom: 1.2mm;
    margin-bottom: 2.5mm;
}

.subsection {
    margin-bottom: 2.5mm;
}

.meta {
    color: var(--muted);
    font-size: 8.7pt;
    margin-bottom: 1mm;
}

.bullets {
    margin-top: 1mm;
}

.tag-list {
    display: flex;
    flex-wrap: wrap;
    gap: 1.5mm 2.5mm;
    padding: 0;
    margin: 0 0 2mm;
    list-style: none;
}

.tag-list li {
    font-size: 8.5pt;
    color: var(--muted);
}

.link {
    color: inherit;
    text-decoration: none;
}

.footer {
    margin-top: 6mm;
    font-size: 8pt;
    color: var(--muted);
    text-align: center;
}
"""


def _escape(text: str) -> str:
    return html.escape(text, quote=False)


_URL_RE = __import__("re").compile(
    r"https?://[^\s]+|github\.com/[\w\-./]+|linkedin\.com/in/[\w\-./]+"
)


def _linkify_contact_item(item: str) -> str:
    """Render a contact item as HTML, turning recognized URLs/emails/phones into links."""
    escaped = _escape(item)
    if "@" in item and "." in item and " " not in item:
        return f'<a href="mailto:{escaped}">{escaped}</a>'
    digits = "".join(ch for ch in item if ch.isdigit())
    if item.startswith("+") and len(digits) >= 8:
        return f'<a href="tel:{digits}">{escaped}</a>'
    match = _URL_RE.search(item)
    if match:
        url = match.group(0)
        href = url if url.startswith("http") else f"https://{url}"
        label = item[: match.start()].strip()
        label_esc = _escape(label)
        url_esc = _escape(url)
        href_esc = _escape(href)
        if label:
            return f"{label_esc} <a href='{href_esc}'>{url_esc}</a>"
        return f"<a href='{href_esc}'>{url_esc}</a>"
    return escaped


def _render_bullets(bullets: Iterable[Bullet]) -> str:
    if not bullets:
        return ""
    items = "".join(f"<li>{_escape(item.text)}</li>" for item in bullets)
    return f"<ul class='bullets'>{items}</ul>"


def _render_skills(skills: Iterable[tuple[str, list[str]]]) -> str:
    parts: list[str] = []
    for title, values in skills:
        if not values:
            continue
        title_lower = title.lower()
        if "soft" in title_lower or "comportament" in title_lower:
            items = "".join(f"<li>{_escape(value)}</li>" for value in values)
            parts.append(
                f"<div class='subsection'><h3>{_escape(title)}</h3><ul class='bullets'>{items}</ul></div>"
            )
        else:
            skills_text = ", ".join(_escape(value) for value in values)
            parts.append(
                f"<div class='subsection'><h3>{_escape(title)}</h3><p>{skills_text}</p></div>"
            )
    return "".join(parts)


def _render_experience(experiences: Iterable[ExperienceItem]) -> str:
    parts: list[str] = []
    for experience in experiences:
        parts.append(
            "<article class='subsection'>"
            f"<h3>{_escape(experience.title)}</h3>"
            f"<p class='meta'>{_escape(experience.organization)}"
            f"{f' • {_escape(experience.dates)}' if experience.dates else ''}</p>"
            f"{_render_bullets(experience.bullets)}"
            "</article>"
        )
    return "".join(parts)


def _render_projects(projects: Iterable[ProjectItem]) -> str:
    parts: list[str] = []
    for project in projects:
        link = f"<a class='link' href='https://{project.url}'>{_escape(project.url)}</a>" if project.url else ""
        parts.append(
            "<article class='subsection'>"
            f"<h3>{_escape(project.title)}</h3>"
            f"<p class='meta'>{link}</p>"
            f"{_render_bullets(project.bullets)}"
            "</article>"
        )
    return "".join(parts)


def _render_education(education_items: Iterable[EducationItem]) -> str:
    parts: list[str] = []
    for item in education_items:
        meta_parts = [part for part in [item.institution, item.location, item.dates] if part]
        parts.append(
            "<article class='subsection'>"
            f"<h3>{_escape(item.title)}</h3>"
            f"<p class='meta'>{_escape(' • '.join(meta_parts))}</p>"
            f"{_render_bullets(item.bullets)}"
            "</article>"
        )
    return "".join(parts)


def _render_certifications(certifications: Iterable[CertificationItem]) -> str:
    parts: list[str] = []
    for item in certifications:
        meta_parts = [part for part in [item.issuer, item.dates] if part]
        parts.append(
            "<article class='subsection'>"
            f"<h3>{_escape(item.title)}</h3>"
            f"<p class='meta'>{_escape(' • '.join(meta_parts))}</p>"
            "</article>"
        )
    return "".join(parts)


def _render_languages(languages: Iterable[str]) -> str:
    if not languages:
        return ""
    items = "".join(f"<li>{_escape(language)}</li>" for language in languages)
    return f"<ul class='bullets'>{items}</ul>"


def render_resume(resume: Resume) -> str:
    contact_items = [
        resume.contact.location,
        resume.contact.email,
        resume.contact.phone
    ]
    contact_html = "".join(
        f"<li> {_linkify_contact_item(item)}</li>" for item in contact_items if item
    )
    contact_links_html = "".join( f"<li>{name.title()}: {_linkify_contact_item(item)}</li>" for link_dict in resume.contact.links for name, item in link_dict.items())

    contact_html = contact_html + contact_links_html

    sections = []
    if resume.objective:
        sections.append(
            "<section class='section'>"
            f"<div class='section-header'><h2>{resume.toppics["objective"]}</h2></div>"
            f"<p class='summary'>{_escape(resume.objective)}</p>"
            "</section>"
        )
    if resume.summary:
        sections.append(
            "<section class='section'>"
            f"<div class='section-header'><h2>{resume.toppics["summary"]}</h2></div>"
            f"<p class='summary'>{_escape(resume.summary)}</p>"
            "</section>"
        )
    if resume.skills:
        sections.append(
            "<section class='section'>"
            f"<div class='section-header'><h2>{resume.toppics["skills"]}</h2></div>"
            f"{_render_skills(resume.skills)}"
            "</section>"
        )
    if resume.experiences:
        sections.append(
            "<section class='section'>"
            f"<div class='section-header'><h2>{resume.toppics["experiences"]}</h2></div>"
            f"{_render_experience(resume.experiences)}"
            "</section>"
        )
    if resume.projects:
        sections.append(
            "<section class='section'>"
            f"<div class='section-header'><h2>{resume.toppics["projects"]}</h2></div>"
            f"{_render_projects(resume.projects)}"
            "</section>"
        )
    if resume.education:
        sections.append(
            "<section class='section'>"
            f"<div class='section-header'><h2>{resume.toppics["education"]}</h2></div>"
            f"{_render_education(resume.education)}"
            "</section>"
        )
    if resume.certifications:
        sections.append(
            "<section class='section'>"
            f"<div class='section-header'><h2>{resume.toppics["certifications"]}</h2></div>"
            f"{_render_certifications(resume.certifications)}"
            "</section>"
        )
    if resume.languages:
        sections.append(
            "<section class='section'>"
            f"<div class='section-header'><h2>{resume.toppics["language"]}</h2></div>"
            f"{_render_languages(resume.languages)}"
            "</section>"
        )

    body = f"""
    <main>
      <header>
        <h1>{_escape(resume.name)}</h1>
        {f'<p class=\'role\'>{_escape(resume.contact.role)}</p>' if resume.contact.role else ''}
        <ul class='contact-list'>{contact_html}</ul>
      </header>
      {''.join(sections)}
    </main>
    """

    return f"""<!DOCTYPE html>
<html lang='pt-BR'>
<head>
  <meta charset='UTF-8'>
  <style>{CSS}</style>
</head>
<body>{body}</body>
</html>"""


def write_resume_pdf(resume: Resume, output_path: str | Path) -> Path:
    html_document = render_resume(resume)
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    HTML(string=html_document).write_pdf(str(output))
    return output
