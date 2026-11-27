from __future__ import annotations

import unicodedata
from pathlib import Path
from typing import List

from cv_models import (
    Bullet,
    CertificationItem,
    Contact,
    EducationItem,
    ExperienceItem,
    ProjectItem,
    Resume,
    Section,
)


class MarkdownResumeParser:
    """Parses the existing markdown resume into a structured model.

    The input remains compatible with the current LLM-generated markdown while
    the inner representation becomes reusable for any renderer.
    """

    def __init__(self, content: str):
        self.lines = content.splitlines()

    def parse(self) -> Resume:
        section = {}
        resume = Resume()
        sections = self._split_sections()

        preamble = sections.get("__preamble__", [])
        resume.name = self._extract_name(preamble)
        resume.contact = self._parse_contact(preamble)
        if not resume.name:
            resume.name = self._extract_name_from_lines(self.lines)

        for section_name, lines in sections.items():
            if section_name == "__preamble__":
                continue
            
            normalized_name = self._normalize_section_name(section_name)
            if normalized_name in {"RESUMOPROFISSIONAL", "SUMMARY"}:
                resume.toppics["summary"] = normalized_name
                resume.summary = self._clean_text(self._join_non_empty(lines))
            elif normalized_name in {"OBJETIVO", "OBJECTIVE"}:
                resume.toppics["objective"] = normalized_name
                resume.objective = self._clean_text(self._join_non_empty(lines))
            elif normalized_name in {"PROJETOS", "PROJECT", "PROJECTS", "GITHUB"}:   
                resume.toppics["projects"] = normalized_name
                resume.projects = self._parse_projects(lines)
            elif normalized_name in {"FORMACAO", "EDUCATION"}:   
                resume.toppics["education"] = normalized_name             
                resume.education = self._parse_education(lines)
            elif normalized_name in {"IDIOMAS", "LANGUAGES"}:
                resume.toppics["language"] = normalized_name              
                resume.languages = self._parse_list_lines(lines)
            elif normalized_name in {"COMPETENCIASTECNICAS", "SKILLS", "HABILIDADES", "HARDSKILLS", "SOFTSKILLS"}:
                resume.toppics["skills"] = normalized_name               
                resume.skills = self._parse_skills(lines)
            elif normalized_name in {"CONQUISTAS", "ACHIEVEMENTS"}:
                resume.toppics["achievements"] = normalized_name             
                resume.achievements = self._parse_projects(lines)
            elif normalized_name in {"EXPERIENCIA", "EXPERIENCE"}:
                resume.toppics["experiences"] = normalized_name              
                resume.experiences = self._parse_experience(lines)
            elif normalized_name in {"CERTIFICACOES", "CERTIFICATIONS"}:
                resume.toppics["certifications"] = normalized_name             
                resume.certifications = self._parse_certifications(lines)
            else:
                resume.extra_sections.append(Section(title=section_name, items=[self._join_non_empty(lines)]))

        return resume

    def _split_sections(self) -> dict[str, List[str]]:
        sections: dict[str, List[str]] = {"__preamble__": []}
        current_name = "__preamble__"
        current_lines: List[str] = []

        for line in self.lines:
            stripped = line.strip()
            if stripped.startswith("## "):
                if current_name != "__preamble__" or current_lines:
                    sections[current_name] = current_lines
                current_name = stripped[3:].strip().upper()
                sections[current_name] = []
                current_lines = []
                continue

            if current_name == "__preamble__":
                current_lines.append(line)
            else:
                current_lines.append(line)

        if current_lines and current_name == "__preamble__":
            sections["__preamble__"] = current_lines
        elif current_name != "__preamble__":
            sections[current_name] = current_lines

        return sections

    def _extract_name(self, lines: List[str]) -> str:
        for line in lines:
            stripped = line.strip()
            if stripped.startswith("# "):
                return stripped[2:].strip()
        return ""

    def _extract_name_from_lines(self, lines: List[str]) -> str:
        for line in lines:
            stripped = line.strip()
            if stripped.startswith("# "):
                return stripped[2:].strip()
        return ""

    def _parse_contact(self, lines: List[str]) -> Contact:
        contact = Contact()
        past_name = False
        role_assigned = False
        for line in lines:
            stripped = line.strip()
            if not stripped:
                continue
            if stripped.startswith("# "):
                past_name = True
                continue
            if past_name and not role_assigned:
                # A primeira linha após o nome pode ser cargo-alvo OU linha de contato.
                # Se contiver email/telefone, é contato.
                if self._looks_like_contact_line(stripped):
                    role_assigned = True
                    self._assign_contact_line(contact, stripped)
                else:
                    contact.role = stripped
                    role_assigned = True
                continue
            self._assign_contact_line(contact, stripped)
        return contact

    def _looks_like_contact_line(self, value: str) -> bool:
        if self._contact_label(value):
            return True
        if "@" in value and "." in value:
            return True
        digits = "".join(ch for ch in value if ch.isdigit())
        if len(digits) >= 8:
            return True
        return False

    def _assign_contact_line(self, contact: Contact, stripped: str) -> None:
        if "|" in stripped:
            for part in [item.strip() for item in stripped.split("|") if item.strip()]:
                self._assign_contact_value(contact, part)
        else:
            self._assign_contact_value(contact, stripped)

    def _assign_contact_value(self, contact: Contact, value: str) -> None:
        value = self._strip_bullet_prefix(value).strip()
        if not value:
            return

        label = self._contact_label(value)
        if label:
            value = value.split(":", 1)[1].strip()
            if not value:
                return
            if label == "role":
                contact.role = value
                return
            if label == "location":
                contact.location = value
                return
            if label == "email":
                contact.email = value
                return
            if label == "phone":
                contact.phone = value
                return
            if label == "link":
                found_name = [name for name in ["linkedin", "portifolio", "github"] if name in value.lower()]
                if found_name:
                    contact.links.append({found_name[0]: value})
            return

        if "@" in value and "." in value:
            contact.email = value
            return
        if self._looks_like_phone(value):
            contact.phone = value
            return
        if value.startswith(("http://", "https://")):
            contact.links.append(value)
            return

        if not contact.location:
            contact.location = value

    def _contact_label(self, value: str) -> str:
        value = self._strip_bullet_prefix(value).strip()
        if ":" not in value:
            return ""
        label = self._normalize_section_name(value.split(":", 1)[0])
        labels = {
            "CIDADE": "location",
            "LOCALIZACAO": "location",
            "EMAIL": "email",
            "TELEFONE": "phone",
            "CELULAR": "phone",
            "CARGO": "role",
            "PORTFOLIO": "link",
            "LINKEDIN": "link",
            "GITHUB": "link",
        }
        return labels.get(label, "")

    def _looks_like_phone(self, value: str) -> bool:
        digits = "".join(ch for ch in value if ch.isdigit())
        return len(digits) >= 8

    def _preamble_index_without_name(self, lines: List[str]) -> List[str]:
        name = self._extract_name(lines)
        result: List[str] = []
        for line in lines:
            stripped = line.strip()
            if stripped.startswith("# "):
                continue
            if stripped == name and not result:
                continue
            result.append(line)
        return result

    def _parse_projects(self, lines: List[str]) -> List[ProjectItem]:
        blocks = self._split_subsections(lines)
        projects: List[ProjectItem] = []
        for block in blocks:
            title = ""
            url = ""
            bullets: List[Bullet] = []
            for raw in block:
                stripped = raw.strip()
                if not stripped:
                    continue
                if stripped.startswith(("http://", "https://", "github.com/")):
                    url = stripped
                elif self._is_bullet_line(stripped):
                    bullets.append(Bullet(text=self._strip_bullet_prefix(stripped)))
                elif not title:
                    title = stripped
            if title or url or bullets:
                projects.append(ProjectItem(title=title, url=url, bullets=bullets))
        return projects

    def _parse_education(self, lines: List[str]) -> List[EducationItem]:
        blocks = self._split_subsections(lines)
        education_items: List[EducationItem] = []
        for block in blocks:
            title = ""
            institution = ""
            location = ""
            dates = ""
            bullet_texts: List[str] = []
            for raw in block:
                stripped = raw.strip()
                if not stripped:
                    continue
                if self._is_bullet_line(stripped):
                    text = self._strip_bullet_prefix(stripped)
                    for part in text.split(","):
                        cleaned = part.strip()
                        if cleaned and cleaned not in bullet_texts:
                            bullet_texts.append(cleaned)
                elif not title:
                    title = stripped
                elif not institution and "•" not in stripped:
                    institution = stripped
                elif "•" in stripped:
                    parts = [part.strip() for part in stripped.split("•") if part.strip()]
                    if parts:
                        institution = parts[0]
                    if len(parts) > 1:
                        location = parts[1]
                    if len(parts) > 2:
                        dates = parts[2]
            
            bullets: List[Bullet] = []
            if bullet_texts:
                combined_text = ", ".join(bullet_texts)
                bullets = [Bullet(text=combined_text)]

            if title or institution or bullets:
                education_items.append(EducationItem(title=title, institution=institution, location=location, dates=dates, bullets=bullets))
        return education_items

    def _parse_experience(self, lines: List[str]) -> List[ExperienceItem]:
        blocks = self._split_subsections(lines)
        experiences: List[ExperienceItem] = []
        for block in blocks:
            title = ""
            organization = ""
            dates = ""
            bullets: List[Bullet] = []
            for raw in block:
                stripped = raw.strip()
                if not stripped:
                    continue
                if self._is_bullet_line(stripped):
                    bullets.append(Bullet(text=self._strip_bullet_prefix(stripped)))
                elif not title:
                    title = stripped
                elif not organization:
                    organization = stripped
                elif not dates:
                    dates = stripped
            if title or organization or bullets:
                experiences.append(ExperienceItem(title=title, organization=organization, dates=dates, bullets=bullets))
        return experiences

    def _parse_certifications(self, lines: List[str]) -> List[CertificationItem]:
        blocks = self._split_subsections(lines)
        certifications: List[CertificationItem] = []
        for block in blocks:
            title = ""
            issuer = ""
            dates = ""
            for raw in block:
                stripped = raw.strip()
                if not stripped:
                    continue
                if not title:
                    title = stripped
                elif not issuer:
                    issuer = stripped
                elif not dates:
                    dates = stripped
            if title or issuer or dates:
                certifications.append(CertificationItem(title=title, issuer=issuer, dates=dates))
        return certifications

    def _parse_skills(self, lines: List[str]) -> List[tuple[str, List[str]]]:
        blocks = self._split_subsections(lines)
        skills: List[tuple[str, List[str]]] = []
        for block in blocks:
            title = ""
            values: List[str] = []
            for raw in block:
                stripped = raw.strip()
                if not stripped:
                    continue
                if not title:
                    title = stripped
                else:
                    cleaned = self._strip_bullet_prefix(stripped)
                    title_lower = title.lower()
                    if "soft" in title_lower or "comportament" in title_lower:
                        if cleaned:
                            values.append(cleaned)
                    else:
                        values.extend([item.strip() for item in cleaned.split(",") if item.strip()])
            if title or values:
                skills.append((title, values))
        return skills

    def _split_subsections(self, lines: List[str]) -> List[List[str]]:
        blocks: List[List[str]] = []
        current: List[str] = []
        for line in lines:
            stripped = line.strip()
            if stripped.startswith("### "):
                if current:
                    blocks.append(current)
                current = [stripped[4:].strip()]
                continue
            if stripped or current:
                current.append(line)
        if current:
            blocks.append(current)
        return blocks

    def _parse_list_lines(self, lines: List[str]) -> List[str]:
        values: List[str] = []
        for line in lines:
            stripped = line.strip()
            if not stripped:
                continue
            if self._is_bullet_line(stripped):
                values.append(self._strip_bullet_prefix(stripped))
            else:
                values.append(stripped)
        return values

    def _normalize_section_name(self, section_name: str) -> str:
        normalized = unicodedata.normalize("NFKD", section_name)
        ascii_text = normalized.encode("ascii", "ignore").decode("ascii")
        return "".join(ch for ch in ascii_text.upper() if ch.isalnum())

    def _is_bullet_line(self, line: str) -> bool:
        return line.startswith(("- ", "* "))

    def _strip_bullet_prefix(self, line: str) -> str:
        for prefix in ("- ", "* "):
            if line.startswith(prefix):
                return line[len(prefix):].strip()
        return line.strip()

    def _clean_text(self, text: str) -> str:
        return " ".join(part.strip() for part in text.splitlines() if part.strip())

    def _join_non_empty(self, lines: List[str]) -> str:
        return "\n".join(line.strip() for line in lines if line.strip())


def parse_markdown_resume(markdown_text: str) -> Resume:
    return MarkdownResumeParser(markdown_text).parse()


def load_resume_from_markdown(path_or_text: str | Path) -> Resume:
    if isinstance(path_or_text, Path):
        markdown_text = path_or_text.read_text(encoding="utf-8")
    else:
        candidate = str(path_or_text)
        try:
            markdown_path = Path(candidate)
            markdown_text = markdown_path.read_text(encoding="utf-8") if markdown_path.exists() else candidate
        except (OSError, ValueError):
            markdown_text = candidate

    return parse_markdown_resume(markdown_text)
