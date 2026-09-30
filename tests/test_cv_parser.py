from pathlib import Path

from cv_parser import load_resume_from_markdown
from cv_renderer import render_resume


def test_parse_resume_from_markdown_sample():
    sample = Path("base/curriculo.md").read_text(encoding="utf-8")
    resume = load_resume_from_markdown(sample)

    assert resume.name
    assert resume.summary
    assert resume.projects
    assert resume.experiences
    assert resume.education
    assert resume.languages


def test_parse_labeled_contact_fields():
    markdown = """# Ana Silva

- Cidade: Maceió, AL, Brasil
- Email: ana@example.com
- Telefone: +55 82 99999-9999
- Portfólio: https://example.com/portfolio
- LinkedIn: https://linkedin.com/in/ana-silva
- Github: https://github.com/ana-silva
"""

    contact = load_resume_from_markdown(markdown).contact

    assert contact.role == ""
    assert contact.location == "Maceió, AL, Brasil"
    assert contact.email == "ana@example.com"
    assert contact.phone == "+55 82 99999-9999"
    assert contact.links == [
        "https://example.com/portfolio",
        "https://linkedin.com/in/ana-silva",
        "https://github.com/ana-silva",
    ]

def test_parse_portuguese_sections_with_star_bullets():
    markdown = """# Ana Silva

## RESUMO PROFISSIONAL

Sou desenvolvedora backend com foco em Python.

## COMPETÊNCIAS TÉCNICAS

### Linguagens

* Python, Go

## EXPERIÊNCIA

### Desenvolvedora

**Empresa** | 2023 - 2024

* Implementou APIs.

## PROJETOS

### API Central

* Criou serviço de autenticação.

## FORMAÇÃO

### Engenharia de Software

**UFPE** | Recife, PE | 2020 - 2024

* TCC em arquitetura.

## IDIOMAS

* Inglês
"""

    resume = load_resume_from_markdown(markdown)

    assert resume.name == "Ana Silva"
    assert resume.summary
    assert resume.skills
    assert resume.experiences
    assert resume.projects
    assert resume.education
    assert resume.languages

    html_output = render_resume(resume)
    assert "Python, Go" in html_output
    assert "<h3>Linguagens</h3>" in html_output
    assert "<ul class='bullets'>" in html_output
    assert "Inglês" in html_output


def test_education_single_bullet_comma_separated():
    markdown = """# Carlos Souza

## FORMAÇÃO

### Ciência da Computação

UnB • Brasília, DF • 2021 - 2025

- Algoritmos e Estruturas de Dados
- Engenharia de Software
- Banco de Dados
"""

    resume = load_resume_from_markdown(markdown)
    assert len(resume.education) == 1
    edu = resume.education[0]
    assert len(edu.bullets) == 1
    assert "Algoritmos e Estruturas de Dados, Engenharia de Software, Banco de Dados" in edu.bullets[0].text


