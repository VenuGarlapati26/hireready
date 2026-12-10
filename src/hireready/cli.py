"""``hireready`` command-line interface."""

from __future__ import annotations

import argparse
import sys
from typing import List, Optional

from . import __version__, render, tracker
from .ats import check_resume
from .bullets import analyse_bullets
from .match import match
from .skills import category_of, find_skills
from .textio import Document, from_text, read_document


def _read(path: str) -> Document:
    if path == "-":
        return from_text(sys.stdin.read())
    return read_document(path)


def _out(args, text: str) -> None:
    if getattr(args, "output", None):
        with open(args.output, "w", encoding="utf-8") as fh:
            fh.write(text)
    else:
        sys.stdout.write(text)


def cmd_match(args) -> int:
    resume, job = _read(args.resume), _read(args.job)
    r = match(resume.text, job.text)
    text = {"json": lambda: render.to_json(r.to_dict()), "markdown": lambda: render.match_markdown(r)}.get(
        args.format, lambda: render.match_text(r))()
    _out(args, text)
    return 0 if args.min_score is None or r.score >= args.min_score else 1


def cmd_ats(args) -> int:
    r = check_resume(_read(args.resume))
    text = {"json": lambda: render.to_json(r.to_dict()), "markdown": lambda: render.ats_markdown(r)}.get(
        args.format, lambda: render.ats_text(r))()
    _out(args, text)
    return 0 if args.min_score is None or r.score >= args.min_score else 1


def cmd_bullets(args) -> int:
    findings = analyse_bullets(_read(args.resume).text)
    if args.format == "json":
        _out(args, render.to_json([f.__dict__ for f in findings]))
    else:
        _out(args, render.bullets_text(findings))
    return 0


def cmd_scan(args) -> int:
    resume, job = _read(args.resume), _read(args.job)
    m, a = match(resume.text, job.text), check_resume(resume)
    if args.format == "json":
        _out(args, render.to_json({"match": m.to_dict(), "ats": a.to_dict()}))
    elif args.format == "markdown":
        _out(args, render.match_markdown(m) + "\n" + render.ats_markdown(a))
    else:
        _out(args, render.match_text(m) + render.ats_text(a))
    return 0


def cmd_skills(args) -> int:
    found = find_skills(_read(args.file).text)
    if args.format == "json":
        _out(args, render.to_json(found))
        return 0
    by_cat = {}
    for s, n in found.items():
        by_cat.setdefault(category_of(s), []).append(f"{s}" + (f" ×{n}" if n > 1 else ""))
    lines = [f"  {render.c(cat, render.BOLD):<14} {', '.join(sorted(v))}" for cat, v in sorted(by_cat.items())]
    _out(args, "\n" + ("\n".join(lines) if lines else "  No known skills found.") + "\n\n")
    return 0


def cmd_track(args) -> int:
    sub = args.track_cmd
    try:
        if sub == "add":
            a = tracker.add(args.company, args.role, status=args.status, url=args.url or "",
                            notes=args.notes or "", match_score=args.score)
            print(f"Added #{a.id}: {a.company} — {a.role} [{a.status}]")
        elif sub == "update":
            a = tracker.update(args.id, status=args.status, notes=args.note)
            print(f"Updated #{a.id}: {a.company} — {a.role} [{a.status}]")
        elif sub == "rm":
            tracker.remove(args.id)
            print(f"Removed #{args.id}")
        elif sub == "due":
            items = tracker.due(args.days)
            if not items:
                print(f"Nothing to follow up on (no active applications quiet for {args.days}+ days).")
            for a in items:
                print(f"  #{a.id} {a.company} — {a.role} [{a.status}] last update {a.updated_on}: send a follow-up")
        elif sub == "stats":
            s = tracker.stats()
            print(f"  {s['total']} applications · response rate {s['response_rate']}% · "
                  f"interview rate {s['interview_rate']}%")
            for k, v in s["by_status"].items():
                print(f"    {k:<10} {v}")
        elif sub == "export":
            print(tracker.markdown_export(status=args.status))
        else:  # list
            apps = tracker.load()
            if args.status:
                apps = [a for a in apps if a.status == args.status]
            if not apps:
                print("No applications yet. Add one: hireready track add \"Company\" \"Role\"")
            for a in apps:
                score = f" match {a.match_score}" if a.match_score else ""
                print(f"  #{a.id:<3} {a.status:<10} {a.company} — {a.role}{score}  "
                      + render.c(f"(applied {a.applied_on or '—'}, updated {a.updated_on})", render.DIM))
            print(render.c(f"\n  Data: {tracker.db_path()}", render.DIM))
    except (KeyError, ValueError) as exc:
        print(f"hireready: {exc.args[0] if exc.args else exc}", file=sys.stderr)
        return 2
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="hireready",
        description="Check your resume against a job description, fix ATS problems, and track applications. "
                    "Runs locally: nothing is uploaded.",
    )
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = p.add_subparsers(dest="command", metavar="command")

    def fmt(sp):
        sp.add_argument("-f", "--format", choices=["text", "json", "markdown"], default="text")
        sp.add_argument("-o", "--output", help="Write to a file instead of the terminal.")

    sp = sub.add_parser("scan", help="Match + ATS check in one go (start here).")
    sp.add_argument("resume", help="Resume file (.pdf, .docx, .md, .txt) or - for stdin")
    sp.add_argument("job", help="Job description file, or - for stdin")
    fmt(sp)
    sp.set_defaults(func=cmd_scan)

    sp = sub.add_parser("match", help="Score how well your resume matches a job description.")
    sp.add_argument("resume")
    sp.add_argument("job")
    sp.add_argument("--min-score", type=int, help="Exit 1 if the score is below this.")
    fmt(sp)
    sp.set_defaults(func=cmd_match)

    sp = sub.add_parser("ats", help="Check that applicant tracking systems can read your resume.")
    sp.add_argument("resume")
    sp.add_argument("--min-score", type=int, help="Exit 1 if the score is below this.")
    fmt(sp)
    sp.set_defaults(func=cmd_ats)

    sp = sub.add_parser("bullets", help="Line-by-line feedback on your bullet points.")
    sp.add_argument("resume")
    fmt(sp)
    sp.set_defaults(func=cmd_bullets)

    sp = sub.add_parser("skills", help="List the skills found in a resume or job description.")
    sp.add_argument("file")
    fmt(sp)
    sp.set_defaults(func=cmd_skills)

    tp = sub.add_parser("track", help="Track your job applications (stored locally as CSV).")
    ts = tp.add_subparsers(dest="track_cmd", metavar="action")
    a = ts.add_parser("add", help="Add an application.")
    a.add_argument("company")
    a.add_argument("role")
    a.add_argument("--status", default="applied", choices=tracker.STATUSES)
    a.add_argument("--url")
    a.add_argument("--notes")
    a.add_argument("--score", type=int, help="Match score from `hireready match`.")
    ts.add_parser("list", help="List applications.").add_argument("--status", choices=tracker.STATUSES)
    e = ts.add_parser("export", help="Export applications as a Markdown table.")
    e.add_argument("--format", choices=["markdown"], default="markdown")
    e.add_argument("--status", choices=tracker.STATUSES)
    u = ts.add_parser("update", help="Change status or add a note.")
    u.add_argument("id", type=int)
    u.add_argument("--status", choices=tracker.STATUSES)
    u.add_argument("--note")
    ts.add_parser("rm", help="Delete an application.").add_argument("id", type=int)
    ts.add_parser("due", help="Applications to follow up on.").add_argument("--days", type=int, default=7)
    ts.add_parser("stats", help="Response and interview rates.")
    tp.set_defaults(func=cmd_track, track_cmd="list")
    return p


def _utf8_stdio() -> None:
    """Windows consoles default to a legacy code page that can't print the
    report's symbols (bars, check marks). Switch to UTF-8 where possible."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):  # pragma: no cover - non-standard streams
            pass


def main(argv: Optional[List[str]] = None) -> int:
    _utf8_stdio()
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "func", None):
        parser.print_help()
        return 0
    try:
        return args.func(args)
    except (OSError, ValueError, ImportError) as exc:
        print(f"hireready: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
