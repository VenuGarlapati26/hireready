"""Parse a job description into required skills, preferred skills and other
signals (years of experience, degree, job title, important keywords)."""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from .skills import find_skills

REQUIRED_HEADINGS = re.compile(
    r"^\W*(requirements?|required|qualifications?|minimum qualifications|basic qualifications|must[- ]haves?|"
    r"what you(?:'|’)?ll need|what we(?:'|’)?re looking for|who you are|you have|skills|"
    r"required skills|technical skills|responsibilities|what you(?:'|’)?ll do|key responsibilities|the role|"
    r"requisitos(?: mínimos)?(?=[\s:*#]*$))\b",
    re.IGNORECASE,
)
PREFERRED_HEADINGS = re.compile(
    r"^\W*(preferred|preferred qualifications|nice[- ]to[- ]haves?|bonus(?: points)?|pluses|"
    r"good to have|desired|additional qualifications|it(?:'|’)?s a plus|deseables?(?=[\s:*#]*$))\b",
    re.IGNORECASE,
)
OTHER_HEADINGS = re.compile(
    r"^\W*(benefits|perks|about us|about the company|who we are|compensation|salary|equal opportunity|"
    r"our values|why join|location|beneficios(?=[\s:*#]*$))\b",
    re.IGNORECASE,
)
INLINE_PREFERRED = re.compile(r"\b(preferred|a plus|nice to have|bonus|is a plus|desirable|ideally)\b", re.IGNORECASE)
YEARS = re.compile(
    r"(\d{1,2})\s*\+?\s*(?:-|to|–|\ba\b)?\s*(?:\d{1,2}\s*)?\+?\s*(?:years|yrs|años?)\b",
    re.IGNORECASE,
)
DEGREE = re.compile(r"\b(bachelor'?s?|master'?s?|ph\.?d|b\.?s\.?|m\.?s\.?|b\.?tech|m\.?tech|mba|degree)\b",
                    re.IGNORECASE)

_STOP = set("""
a about above after again all also am an and any are as at be because been before being below between both but by
can could did do does doing down during each few for from further had has have having he her here hers herself him
himself his how i if in into is it its itself just me more most my myself no nor not now of off on once only or other
our ours ourselves out over own same she should so some such than that the their theirs them themselves then there
these they this those through to too under until up very was we were what when where which while who whom why will
with would you your yours yourself yourselves us via per etc including within across using use used work working
team teams role company experience years year strong ability able skills skill knowledge understanding excellent
good great new well including plus preferred required requirements qualifications responsibilities job candidate
candidates looking join help build building develop developing support supporting ensure across environment
opportunity apply position must will we're you'll our who what
""".split())


@dataclass
class JobDescription:
    text: str
    title: Optional[str] = None
    required: Dict[str, int] = field(default_factory=dict)
    preferred: Dict[str, int] = field(default_factory=dict)
    min_years: Optional[int] = None
    degree: Optional[str] = None
    keywords: List[str] = field(default_factory=list)  # important non-lexicon terms

    @property
    def all_skills(self) -> Dict[str, int]:
        merged = dict(self.preferred)
        for k, v in self.required.items():
            merged[k] = merged.get(k, 0) + v
        return merged


def _guess_title(lines: List[str]) -> Optional[str]:
    for line in lines[:5]:
        s = line.strip(" #*-\t")
        if 3 <= len(s) <= 80 and not s.endswith(".") and re.search(
                r"\b(engineer|developer|analyst|manager|designer|scientist|lead|architect|specialist|consultant|"
                r"administrator|tester|qa|intern|director|associate|coordinator|officer|executive)\b", s, re.I):
            return s
    return None


def parse_job_description(text: str) -> JobDescription:
    lines = text.splitlines()
    jd = JobDescription(text=text, title=_guess_title(lines))

    # Text before the first heading is usually a company/role intro. Company
    # names there ("Acme Logistics") would otherwise become required skills, so
    # intro skills only count as preferred when the posting has real headings.
    section = "intro"
    intro: Dict[str, int] = {}
    saw_heading = False
    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        is_heading = len(stripped) < 60 and (stripped.endswith(":") or stripped.isupper() or
                                             stripped.startswith("#") or not re.search(r"[.,;]", stripped))
        if is_heading and PREFERRED_HEADINGS.search(stripped):
            section, saw_heading = "preferred", True
            continue
        if is_heading and OTHER_HEADINGS.search(stripped):
            section, saw_heading = "other", True
            continue
        if is_heading and REQUIRED_HEADINGS.search(stripped):
            section, saw_heading = "required", True
            continue
        if section == "other":
            continue
        if section == "intro":
            for skill, n in find_skills(stripped).items():
                intro[skill] = intro.get(skill, 0) + n
            continue
        bucket = "preferred" if (section == "preferred" or INLINE_PREFERRED.search(stripped)) else "required"
        target = jd.preferred if bucket == "preferred" else jd.required
        for skill, n in find_skills(stripped).items():
            target[skill] = target.get(skill, 0) + n

    for skill, n in intro.items():
        target = jd.preferred if saw_heading else jd.required
        target[skill] = target.get(skill, 0) + n

    # A skill listed as required anywhere is required.
    for skill in list(jd.preferred):
        if skill in jd.required:
            jd.required[skill] += jd.preferred.pop(skill)

    years = [int(m) for m in YEARS.findall(text) if 0 < int(m) <= 30]
    jd.min_years = min(years) if years else None
    m = DEGREE.search(text)
    jd.degree = m.group(1) if m else None
    title_words = set(re.findall(r"[A-Za-z]+", jd.title or ""))
    jd.keywords = important_keywords(text, exclude=set(jd.all_skills) | title_words)
    return jd


def important_keywords(text: str, exclude: set, limit: int = 12) -> List[str]:
    """Frequent capitalised terms and acronyms that aren't in the skill lexicon
    (product names, domain words). Useful hints, not scored heavily."""
    exclude_l = {e.lower() for e in exclude}
    words = re.findall(r"\b[A-Z][A-Za-z0-9+#./-]{1,}\b|\b[A-Z]{2,}\b", text)
    counts = Counter(w.strip("./-") for w in words)
    out = []
    for w, n in counts.most_common():
        wl = w.lower()
        if n < 2 or wl in _STOP or wl in exclude_l or len(w) < 2:
            continue
        out.append(w)
        if len(out) >= limit:
            break
    return out
