import json
from datetime import date
from pathlib import Path

import pytest

from hireready import tracker
from hireready.cli import main

EX = Path(__file__).resolve().parent.parent / "examples"
RESUME, JOB = str(EX / "resume_sample.md"), str(EX / "job_backend_engineer.txt")


@pytest.fixture(autouse=True)
def isolated_home(tmp_path, monkeypatch):
    monkeypatch.setenv("HIREREADY_HOME", str(tmp_path / "hr"))


def test_scan_text(capsys):
    assert main(["scan", RESUME, JOB]) == 0
    out = capsys.readouterr().out
    assert "JOB MATCH" in out and "ATS READABILITY" in out


def test_match_json_and_min_score(capsys):
    assert main(["match", RESUME, JOB, "-f", "json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert "score" in data and "required_missing" in data
    assert main(["match", RESUME, JOB, "--min-score", "99"]) == 1


def test_ats_markdown_output_file(tmp_path):
    out = tmp_path / "ats.md"
    assert main(["ats", RESUME, "-f", "markdown", "-o", str(out)]) == 0
    assert out.read_text(encoding="utf-8").startswith("## ATS readability")


def test_bullets_and_skills(capsys):
    assert main(["bullets", RESUME]) == 0
    assert "BULLET REVIEW" in capsys.readouterr().out
    assert main(["skills", JOB, "-f", "json"]) == 0
    assert "Kubernetes" in json.loads(capsys.readouterr().out)


def test_stdin(monkeypatch, capsys):
    import io
    monkeypatch.setattr("sys.stdin", io.StringIO("Requirements:\n- Python\n"))
    assert main(["match", RESUME, "-", "-f", "json"]) == 0
    assert json.loads(capsys.readouterr().out)["required_found"] == ["Python"]


def test_missing_file(capsys):
    assert main(["ats", "nope.txt"]) == 2


def test_tracker_flow(capsys):
    assert main(["track", "add", "Acme", "Backend Engineer", "--score", "72"]) == 0
    assert main(["track", "add", "Globex", "Data Engineer", "--status", "saved"]) == 0
    assert main(["track", "update", "1", "--status", "interview", "--note", "Tue 2pm"]) == 0
    apps = tracker.load()
    assert apps[0].status == "interview" and "Tue 2pm" in apps[0].notes and apps[0].match_score == "72"
    assert apps[1].applied_on == ""
    s = tracker.stats()
    assert s["total"] == 2 and s["interview_rate"] == 100
    assert main(["track", "rm", "2"]) == 0
    assert main(["track", "update", "9", "--status", "offer"]) == 2
    assert main(["track", "list"]) == 0
    assert "Acme" in capsys.readouterr().out


def test_tracker_due():
    tracker.add("Old Co", "Role", today=date(2026, 11, 1))
    tracker.add("New Co", "Role", today=date(2026, 12, 8))
    due = tracker.due(7, today=date(2026, 12, 9))
    assert [a.company for a in due] == ["Old Co"]


def test_tracker_bad_status():
    with pytest.raises(ValueError):
        tracker.add("X", "Y", status="hired")


def test_help_and_version(capsys):
    assert main([]) == 0
    with pytest.raises(SystemExit):
        main(["--version"])


def test_tracker_export_markdown(capsys):
    tracker.add("North | South", "`Data` <Engineer>", status="interview",
                notes="local-only note", url="https://example.invalid/private",
                match_score=0, today=date(2026, 11, 1))
    tracker.update(1, today=date(2026, 11, 2))
    tracker.add("Example", "Saved role", status="saved", today=date(2026, 11, 3))
    before = tracker.db_path().read_bytes()

    assert main(["track", "export", "--format", "markdown"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines == [
        "| Company | Role | Status | Applied | Last update | Match score |",
        "| --- | --- | --- | --- | --- | --- |",
        r"| North \| South | \`Data\` &lt;Engineer&gt; | interview | 2026-11-01 | 2026-11-02 | 0 |",
        "| Example | Saved role | saved |  | 2026-11-03 |  |",
    ]
    assert tracker.db_path().read_bytes() == before

    assert main(["track", "export", "--status", "saved"]) == 0
    assert capsys.readouterr().out.splitlines() == [*lines[:2], lines[3]]

    assert main(["track", "export", "--status", "offer"]) == 0
    assert capsys.readouterr().out.splitlines() == lines[:2]
