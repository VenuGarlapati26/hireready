"""A tiny local job-application tracker stored as CSV.

Default location: ``~/.hireready/applications.csv`` (override with the
``HIREREADY_HOME`` environment variable). The CSV opens in Excel / Google
Sheets, so your data is never locked in.
"""

from __future__ import annotations

import csv
import html
import os
from collections import Counter
from dataclasses import asdict, dataclass, fields
from datetime import date, timedelta
from pathlib import Path
from typing import Dict, List, Optional

STATUSES = ["saved", "applied", "screening", "interview", "offer", "rejected", "ghosted", "withdrawn"]
ACTIVE = {"applied", "screening", "interview"}


@dataclass
class Application:
    id: int
    company: str
    role: str
    status: str = "applied"
    applied_on: str = ""
    updated_on: str = ""
    url: str = ""
    match_score: str = ""
    notes: str = ""


def home() -> Path:
    return Path(os.environ.get("HIREREADY_HOME", Path.home() / ".hireready"))


def db_path() -> Path:
    return home() / "applications.csv"


def load() -> List[Application]:
    p = db_path()
    if not p.exists():
        return []
    with p.open(newline="", encoding="utf-8") as fh:
        names = {f.name for f in fields(Application)}
        out = []
        for row in csv.DictReader(fh):
            clean = {k: v for k, v in row.items() if k in names}
            clean["id"] = int(clean.get("id") or 0)
            out.append(Application(**clean))
        return out


def save(apps: List[Application]) -> None:
    p = db_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    with tmp.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=[f.name for f in fields(Application)])
        w.writeheader()
        for a in apps:
            w.writerow(asdict(a))
    tmp.replace(p)


def _check_status(status: str) -> str:
    s = status.lower().strip()
    if s not in STATUSES:
        raise ValueError(f"Unknown status '{status}'. Use one of: {', '.join(STATUSES)}")
    return s


def add(company: str, role: str, status: str = "applied", url: str = "", notes: str = "",
        match_score: Optional[int] = None, today: Optional[date] = None) -> Application:
    apps = load()
    d = (today or date.today()).isoformat()
    app = Application(
        id=max((a.id for a in apps), default=0) + 1, company=company.strip(), role=role.strip(),
        status=_check_status(status), applied_on=d if status != "saved" else "", updated_on=d,
        url=url, notes=notes, match_score="" if match_score is None else str(match_score),
    )
    apps.append(app)
    save(apps)
    return app


def update(app_id: int, status: Optional[str] = None, notes: Optional[str] = None,
           today: Optional[date] = None) -> Application:
    apps = load()
    for a in apps:
        if a.id == app_id:
            d = (today or date.today()).isoformat()
            if status:
                a.status = _check_status(status)
                if a.status == "applied" and not a.applied_on:
                    a.applied_on = d
            if notes is not None:
                a.notes = (a.notes + " | " if a.notes else "") + notes
            a.updated_on = d
            save(apps)
            return a
    raise KeyError(f"No application with id {app_id}")


def remove(app_id: int) -> None:
    apps = load()
    kept = [a for a in apps if a.id != app_id]
    if len(kept) == len(apps):
        raise KeyError(f"No application with id {app_id}")
    save(kept)


def due(days: int = 7, today: Optional[date] = None) -> List[Application]:
    """Active applications with no update for ``days`` days: time to follow up."""
    cutoff = (today or date.today()) - timedelta(days=days)
    return [a for a in load() if a.status in ACTIVE and a.updated_on and date.fromisoformat(a.updated_on) <= cutoff]


def stats() -> Dict[str, object]:
    apps = load()
    by = Counter(a.status for a in apps)
    applied = sum(v for k, v in by.items() if k != "saved")
    responded = sum(by[k] for k in ("screening", "interview", "offer", "rejected"))
    return {
        "total": len(apps),
        "by_status": {s: by[s] for s in STATUSES if by[s]},
        "response_rate": round(100 * responded / applied) if applied else 0,
        "interview_rate": round(100 * (by["interview"] + by["offer"]) / applied) if applied else 0,
    }


def markdown_export(status: Optional[str] = None) -> str:
    """Render public-facing columns only; leave local notes and URLs out."""
    def cell(value: str) -> str:
        # Escape Markdown characters and HTML without changing the CSV.
        value = html.escape(" ".join(value.splitlines()), quote=False)
        return value.translate(str.maketrans({
            char: f"\\{char}" for char in "\\|`*_[]~"
        }))

    lines = [
        "| Company | Role | Status | Applied | Last update | Match score |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for app in load():
        if status is None or app.status == status:
            values = (app.company, app.role, app.status, app.applied_on,
                      app.updated_on, app.match_score)
            lines.append("| " + " | ".join(cell(value) for value in values) + " |")
    return "\n".join(lines)
