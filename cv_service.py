from __future__ import annotations

from pathlib import Path

from cv_parser import load_resume_from_markdown
from cv_renderer import write_resume_pdf


def generate_resume_pdf(markdown_path: str | Path, output_path: str | Path) -> Path:
    markdown_content = Path(markdown_path).read_text(encoding="utf-8")
    resume = load_resume_from_markdown(markdown_content)
    return write_resume_pdf(resume, output_path)
