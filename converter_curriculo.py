from pathlib import Path

from cv_service import generate_resume_pdf


def convert_md_to_pdf(md_path: str, pdf_path: str):
    output = generate_resume_pdf(md_path, pdf_path)
    print(f"PDF gerado: {output}")


def convert_content_to_pdf(content: str, pdf_path: str):
    temp_path = Path(pdf_path).with_name(f".{Path(pdf_path).stem}_tmp.md")
    temp_path.write_text(content, encoding="utf-8")
    output = generate_resume_pdf(temp_path, pdf_path)
    temp_path.unlink(missing_ok=True)
    print(f"PDF gerado: {output}")
