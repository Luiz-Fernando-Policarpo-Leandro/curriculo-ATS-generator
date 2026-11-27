from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional


@dataclass(slots=True)
class Contact:
    role: str = ""
    location: str = ""
    email: str = ""
    phone: str = ""
    links: list[str] = field(default_factory=list)


@dataclass(slots=True)
class Bullet:
    text: str = ""


@dataclass(slots=True)
class Section:
    title: str = ""
    items: List[object] = field(default_factory=list)


@dataclass(slots=True)
class ExperienceItem:
    title: str = ""
    organization: str = ""
    dates: str = ""
    bullets: List[Bullet] = field(default_factory=list)


@dataclass(slots=True)
class ProjectItem:
    title: str = ""
    url: str = ""
    bullets: List[Bullet] = field(default_factory=list)


@dataclass(slots=True)
class EducationItem:
    title: str = ""
    institution: str = ""
    location: str = ""
    dates: str = ""
    bullets: List[Bullet] = field(default_factory=list)


@dataclass(slots=True)
class CertificationItem:
    title: str = ""
    issuer: str = ""
    dates: str = ""


@dataclass(slots=True)
class Resume:
    toppics: dict[str,str] = field(default_factory=dict)
    name: str = ""
    contact: Contact = field(default_factory=Contact)
    objective: str = ""
    summary: str = ""
    skills: List[tuple[str, List[str]]] = field(default_factory=list)
    experiences: List[ExperienceItem] = field(default_factory=list)
    projects: List[ProjectItem] = field(default_factory=list)
    education: List[EducationItem] = field(default_factory=list)
    certifications: List[CertificationItem] = field(default_factory=list)
    languages: List[str] = field(default_factory=list)
    achievements: List[ProjectItem] = field(default_factory=list)
    extra_sections: List[Section] = field(default_factory=list)