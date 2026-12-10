import io
import zipfile
from datetime import date
from pathlib import Path

from hireready import analyse_bullets, check_resume, estimate_years, from_text, match, read_document

EX = Path(__file__).resolve().parent.parent / "examples"
TODAY = date(2026, 12, 9)


def test_match_example():
    r = match((EX / "resume_sample.md").read_text(encoding="utf-8"),
              (EX / "job_backend_engineer.txt").read_text(encoding="utf-8"), today=TODAY)
    assert 20 <= r.score <= 60
    assert "Python" in r.required_found and "Kubernetes" in r.required_missing
    assert "Kafka" in r.preferred_missing
    assert r.jd_years == 5 and r.resume_years and r.resume_years >= 7
    assert r.degree_found
    assert r.tips


def test_perfect_match_scores_high():
    jd = "Python Developer\nRequirements:\n- Python\n- Django\n- PostgreSQL\n"
    resume = "Python Developer\nEXPERIENCE\nJan 2020 - Present\n- Built Django apps on PostgreSQL in Python"
    r = match(resume, jd, today=TODAY)
    assert r.score >= 90 and r.grade == "A"


def test_empty_jd_does_not_crash():
    assert match("Python", "").score == 0


def test_estimate_years_merges_overlaps():
    text = "Jan 2018 - Dec 2019\nJun 2019 - Dec 2020\n2022 - Present"
    yrs = estimate_years(text, today=date(2026, 1, 1))
    assert 6.9 <= yrs <= 7.1  # 2018-2020 (3y, overlap merged) + 2022-2026 (4y)


def test_estimate_years_none():
    assert estimate_years("no dates here") is None


def test_bullets():
    findings = analyse_bullets(
        "- Responsible for the API\n- Reduced costs by 30% by moving jobs to spot instances\n"
        "- I worked on various things etc\n"
    )
    assert len(findings) == 3
    assert any("weak opener" in i for i in findings[0].issues)
    assert findings[1].ok
    issues = " ".join(findings[2].issues)
    assert "pronouns" in issues and "filler" in issues


def test_ats_on_example():
    r = check_resume(read_document(EX / "resume_sample.md"))
    ids = {c.id: c.passed for c in r.checks}
    assert ids["contact-email"] and ids["section-experience"] and ids["dates"]
    assert not ids["cliches"] and not ids["weak-openers"]
    assert 0 < r.score < 100


def test_ats_bad_resume():
    r = check_resume(from_text("Just some text about me. I like computers."))
    failed = {c.id for c in r.failed}
    assert {"contact-email", "section-experience", "dates"} <= failed
    assert r.score < 50


def test_ats_flags_skill_ratings_and_icon_only_lines():
    for text in ["Python \u25cf\u25cf\u25cf\u25cb\u25cb", "SQL \u2605\u2605\u2605\u2606\u2606",
                 "Go \u25a0\u25a0\u25a0\u25a1\u25a1", "\u260e", "  \u2709\ufe0f \U0001f4cd  "]:
        checks = {c.id: c for c in check_resume(from_text(text)).checks}
        check = checks["plain-text-symbols"]
        assert not check.passed, text
        assert check.severity == "low"
        assert check.fix == "Write the skill or contact detail in plain text."


def test_ats_allows_plain_text_and_labelled_contact_icons():
    for text in ["Python, SQL, Go", "Phone: +1 555 123 4567", "\u260e +1 555 123 4567",
                 "\u2709 alex@example.com", "\U0001f4cd Fictional City", "\u25cf\u25cf", "", "  "]:
        checks = {c.id: c for c in check_resume(from_text(text)).checks}
        assert checks["plain-text-symbols"].passed, text


def _docx(tmp_path, body_xml: str, header: str = "", image: bool = False) -> Path:
    p = tmp_path / "Alex-Rivera-Resume.docx"
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("word/document.xml",
                   '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'
                   + body_xml + "</w:body></w:document>")
        if header:
            z.writestr("word/header1.xml", f"<w:hdr><w:p><w:r><w:t>{header}</w:t></w:r></w:p></w:hdr>")
        if image:
            z.writestr("word/media/image1.png", b"png")
    p.write_bytes(buf.getvalue())
    return p


def test_docx_layout_detection(tmp_path):
    body = ("<w:p><w:r><w:t>EXPERIENCE</w:t></w:r></w:p><w:tbl><w:tr><w:tc><w:p><w:r><w:t>x</w:t></w:r></w:p>"
            "</w:tc></w:tr></w:tbl><w:sectPr><w:cols w:num=\"2\"/></w:sectPr>")
    doc = read_document(_docx(tmp_path, body, header="alex@example.com", image=True))
    assert doc.kind == "docx" and doc.tables == 1 and doc.columns == 2 and doc.images == 1
    r = check_resume(doc)
    failed = {c.id: c for c in r.failed}
    assert {"tables", "columns", "images", "contact-email"} <= set(failed)
    assert "header/footer" in failed["contact-email"].message


def test_unsupported_extension(tmp_path):
    p = tmp_path / "resume.doc"
    p.write_text("x")
    try:
        read_document(p)
    except ValueError as exc:
        assert ".docx" in str(exc)
    else:
        raise AssertionError("expected ValueError")


def test_docx_word_list_bullets(tmp_path):
    body = ('<w:p><w:r><w:t>EXPERIENCE</w:t></w:r></w:p>'
            '<w:p><w:pPr><w:numPr><w:ilvl w:val="0"/></w:numPr></w:pPr><w:r><w:t>Reduced costs by 30%</w:t></w:r></w:p>'
            '<w:p><w:pPr><w:pStyle w:val="ListBullet"/></w:pPr><w:r><w:t>Responsible for the API</w:t></w:r></w:p>'
            '<w:p><w:r><w:t>Tom &amp; Jerry</w:t></w:r></w:p>')
    doc = read_document(_docx(tmp_path, body))
    assert doc.text.splitlines() == ["EXPERIENCE", "- Reduced costs by 30%", "- Responsible for the API",
                                     "Tom & Jerry"]
    assert len(analyse_bullets(doc.text)) == 2
