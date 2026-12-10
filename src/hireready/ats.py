"""ATS readability check: will an applicant tracking system parse this resume?

These are widely-agreed formatting and content hygiene checks (contact info
in the body, standard section headings, no tables or text boxes, dates on
roles, quantified bullets…). No ATS publishes its parser, so treat the score
as a checklist, not a guarantee.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List

from .bullets import analyse_bullets
from .textio import Document

EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE = re.compile(r"(?:\+?\d{1,3}[\s.-]?)?(?:\(\d{2,4}\)|\d{2,5})[\s.-]?\d{3,4}[\s.-]?\d{3,4}")
LINKEDIN = re.compile(r"linkedin\.com/in/", re.IGNORECASE)
SECTION_PATTERNS = {
    "experience": r"(work |professional |relevant )?experience|employment( history)?|work history",
    "education": r"education|academic background|qualifications",
    "skills": r"(technical |core |key )?skills|technologies|tech stack|competencies",
    "summary": r"summary|profile|objective|about me",
}
CLICHES = ["team player", "hard-working", "hardworking", "go-getter", "self-starter", "detail-oriented",
           "results-driven", "think outside the box", "synergy", "dynamic", "passionate", "rockstar", "ninja",
           "guru", "proven track record", "excellent communication skills", "fast learner", "quick learner"]
DATE_STYLES = {
    "Mon YYYY": re.compile(r"\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?\s+(?:19|20)\d{2}\b",
                           re.I),
    "MM/YYYY": re.compile(r"\b(?:0?[1-9]|1[0-2])/(?:19|20)\d{2}\b"),
}


@dataclass
class Check:
    id: str
    passed: bool
    severity: str  # high | medium | low
    message: str
    fix: str = ""


@dataclass
class AtsReport:
    score: int
    checks: List[Check] = field(default_factory=list)
    word_count: int = 0
    bullets_total: int = 0
    bullets_quantified: int = 0

    @property
    def failed(self) -> List[Check]:
        return [c for c in self.checks if not c.passed]

    def to_dict(self):
        return {
            "score": self.score, "word_count": self.word_count,
            "bullets_total": self.bullets_total, "bullets_quantified": self.bullets_quantified,
            "checks": [c.__dict__ for c in self.checks],
        }


_WEIGHT = {"high": 12, "medium": 6, "low": 3}


def _has_heading(text: str, pattern: str) -> bool:
    return re.search(rf"^\W*(?:{pattern})\W*$", text, re.IGNORECASE | re.MULTILINE) is not None


def check_resume(doc: Document) -> AtsReport:
    text = doc.text
    checks: List[Check] = []
    add = lambda *a: checks.append(Check(*a))  # noqa: E731
    head = "\n".join(text.splitlines()[:12])

    has_email = bool(EMAIL.search(text))
    add("contact-email", has_email, "high",
        "Email address found in the resume body." if has_email else "No email address found in the resume body.",
        "Put your email near the top, in normal text.")
    if not has_email and doc.header_footer_text and EMAIL.search(doc.header_footer_text):
        checks[-1].message = "Your email is only in the page header/footer, which many ATS skip."
        checks[-1].fix = "Move contact details into the main body, at the top."
    has_phone = bool(PHONE.search(head))
    add("contact-phone", has_phone, "medium",
        "Phone number found near the top." if has_phone else "No phone number near the top.",
        "Add a phone number in the first lines.")
    add("contact-linkedin", bool(LINKEDIN.search(text)), "low",
        "LinkedIn profile URL found." if LINKEDIN.search(text) else "No LinkedIn URL.",
        "Add linkedin.com/in/your-name; recruiters check it.")

    for key, sev in (("experience", "high"), ("education", "medium"), ("skills", "medium")):
        ok = _has_heading(text, SECTION_PATTERNS[key])
        add(f"section-{key}", ok, sev,
            f"'{key.title()}' section found." if ok else f"No standard '{key.title()}' heading found.",
            f"Use a plain heading like '{key.upper()}' so the ATS can classify the section.")

    words = len(re.findall(r"\b\w+\b", text))
    add("length", 250 <= words <= 1100, "medium",
        f"Length is {words} words.",
        "Aim for ~400–800 words (1 page early career, 2 pages max)." if not 250 <= words <= 1100 else "")

    dated = bool(re.search(r"(?:19|20)\d{2}\s*(?:-|–|—|to)\s*(?:(?:\w+\.?\s+)?(?:19|20)\d{2}|present|current)",
                           text, re.IGNORECASE))
    add("dates", dated, "high",
        "Roles have date ranges." if dated else "No date ranges found for your roles.",
        "Add dates like 'Mar 2021 – Present' to every role; ATS use them to compute experience.")
    styles = [name for name, rx in DATE_STYLES.items() if rx.search(text)]
    add("date-format", len(styles) <= 1, "low",
        "Date format is consistent." if len(styles) <= 1 else "Mixed date formats: " + ", ".join(styles) + ".",
        "Pick one format (e.g. 'Mar 2021') and use it everywhere.")

    findings = analyse_bullets(text)
    quantified = sum(1 for f in findings if not any("no number" in i for i in f.issues))
    weak = [f for f in findings if any(i.startswith("weak opener") for i in f.issues)]
    if findings:
        ratio = quantified / len(findings)
        add("quantified", ratio >= 0.4, "medium",
            f"{quantified} of {len(findings)} bullets include a number or measurable result.",
            "Aim for at least half your bullets to show scale or impact (%, $, users, time).")
        add("weak-openers", not weak, "medium",
            "Bullets start with action verbs." if not weak else
            f"{len(weak)} bullet(s) start weakly ('responsible for', 'worked on', 'helped'…).",
            "Run `hireready bullets` for line-by-line rewrites.")
    else:
        add("bullets", False, "medium", "No bullet points detected.",
            "List achievements as bullets under each role; ATS and recruiters scan them.")

    if re.search(r"\b(I|me|my)\b", text.split("\n", 3)[-1]):
        add("pronouns", False, "low", "Uses first-person pronouns (I, me, my).",
            "Write in implied first person: 'Built X', not 'I built X'.")
    found = [c for c in CLICHES if re.search(rf"\b{re.escape(c)}\b", text, re.IGNORECASE)]
    add("cliches", not found, "low",
        "No clichés found." if not found else "Clichés: " + ", ".join(found) + ".",
        "Replace with evidence: show it with a result instead of claiming it.")

    symbolic_ratings = re.search(r"[\u25cf\u25cb\u2605\u2606\u25a0\u25a1]{3,}", text)
    icon_only_lines = any(
        line.strip() and re.fullmatch(r"[\s\u260e\u2709\U0001f4cd\ufe0f]+", line)
        for line in text.splitlines()
    )
    plain_text = not (symbolic_ratings or icon_only_lines)
    add("plain-text-symbols", plain_text, "low",
        "No graphical skill ratings or icon-only lines." if plain_text else
        "Graphical skill ratings or icon-only lines may not be readable by ATS.",
        "Write the skill or contact detail in plain text.")

    if doc.kind == "docx":
        add("tables", doc.tables == 0, "high",
            "No tables." if not doc.tables else f"{doc.tables} table(s) found; many ATS read tables out of order.",
            "Use plain paragraphs and bullets instead of tables.")
        add("text-boxes", doc.text_boxes == 0, "high",
            "No text boxes." if not doc.text_boxes else f"{doc.text_boxes} text box(es); ATS often skip their content.",
            "Move text out of text boxes into the main document.")
        add("columns", doc.columns <= 1, "high",
            "Single-column layout." if doc.columns <= 1 else f"{doc.columns}-column layout; text may be scrambled.",
            "Use a single-column layout.")
        add("images", doc.images == 0, "low",
            "No images." if not doc.images else f"{doc.images} image(s); ATS ignore images (icons, photos, charts).",
            "Remove photos/skill bars; put any information in text.")
    for w in doc.warnings:
        add("extraction", False, "high", w, "")
    if doc.path:
        name = re.split(r"[\\/]", doc.path)[-1]
        generic = bool(re.match(r"(?i)^(resume|cv|document|untitled|final)[\s_-]*\d*\.", name))
        add("file-name", not generic, "low",
            f"File name '{name}'." if not generic else f"Generic file name '{name}'.",
            "Name it like 'Firstname-Lastname-Resume.pdf'." if generic else "")

    lost = sum(_WEIGHT[c.severity] for c in checks if not c.passed)
    score = max(0, 100 - lost)
    return AtsReport(score=score, checks=checks, word_count=words,
                     bullets_total=len(findings), bullets_quantified=quantified)
