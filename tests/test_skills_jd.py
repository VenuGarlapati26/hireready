import json
from importlib import resources

import pytest

from hireready.jobdesc import parse_job_description
from hireready.skills import find_skills, lexicon


@pytest.mark.parametrize("text,expected", [
    ("Python, k8s, React.js and Node.js on AWS", {"Python", "Kubernetes", "React", "Node.js", "AWS"}),
    ("C++, C#, .NET Core and C", {"C++", "C#", ".NET", "C"}),
    ("Spring Boot microservices with REST APIs", {"Spring Boot", "Microservices", "REST APIs"}),
    ("LLMs, RAG and scikit-learn", {"LLMs", "RAG", "scikit-learn"}),
    ("Teamcenter BOM and ECO/ECR", {"Teamcenter", "BOM", "ECO/ECR"}),
])
def test_finds_skills(text, expected):
    assert expected <= set(find_skills(text))


@pytest.mark.parametrize("text,unexpected", [
    ("Drive go-to-market strategy", "Go"),
    ("Partner with R&D", "R"),
    ("Present to the C-suite", "C"),
    ("the rest of the team", "REST APIs"),
    ("each node in a graph", "Node.js"),
    ("excel at communication", "Excel"),
    ("swift response times", "Swift"),
    ("spring 2026 cohort", "Spring Boot"),
])
def test_avoids_false_positives(text, unexpected):
    assert unexpected not in find_skills(text)


def test_counts_mentions():
    assert find_skills("Python. More Python. python3.")["Python"] == 3


def test_lexicon_is_valid():
    raw = json.loads(resources.files("hireready").joinpath("data/skills.json").read_text(encoding="utf-8"))
    assert len(lexicon()) >= 150
    seen = {}
    for name, spec in raw["skills"].items():
        assert spec["category"]
        for alias in [name, *spec["aliases"]]:
            key = alias.lower()
            assert key not in seen, f"'{alias}' used by both {seen[key]} and {name}"
            seen[key] = name


def test_jd_sections():
    jd = parse_job_description(
        "Data Engineer\n\nAbout Acme Logistics: we move boxes.\n\nRequirements:\n- Python and SQL\n- 3+ years\n"
        "- Bachelor's degree\n\nNice to have:\n- Kafka\n- Terraform\n\nBenefits:\n- Free Python books\n"
    )
    assert jd.title == "Data Engineer"
    assert set(jd.required) == {"Python", "SQL"}
    assert {"Kafka", "Terraform"} <= set(jd.preferred)
    assert "Supply chain" in jd.preferred  # from the intro ("Logistics"): preferred, not required
    assert jd.min_years == 3
    assert jd.degree


def test_jd_spanish_sections():
    jd = parse_job_description(
        "Ingeniera de datos\n\n## Requisitos mínimos\n"
        "- Python y SQL\n- 3 a 5 años de experiencia\n\n"
        "Deseable:\n- Kafka\n\nBENEFICIOS\n- Cursos de Terraform\n"
    )

    assert set(jd.required) == {"Python", "SQL"}
    assert set(jd.preferred) == {"Kafka"}
    assert jd.min_years == 3


@pytest.mark.parametrize("phrase,expected", [
    ("1 año de experiencia", 1),
    ("2+ años de experiencia", 2),
    ("4–6 AÑOS de experiencia", 4),
])
def test_jd_spanish_experience(phrase, expected):
    jd = parse_job_description(f"Requisitos:\n- {phrase}")
    assert jd.min_years == expected


def test_jd_spanish_labels_do_not_consume_list_items():
    jd = parse_job_description(
        "Requisitos:\n- Python\n- Requisitos de despliegue con Docker\n"
        "Deseables:\n- Kafka\n"
    )
    assert set(jd.required) == {"Python", "Docker"}
    assert set(jd.preferred) == {"Kafka"}


def test_inline_preferred_and_required_wins():
    jd = parse_job_description("Requirements:\n- Python\n- Go is a plus\n- Python and Go daily\n")
    assert "Python" in jd.required and "Go" in jd.required and "Go" not in jd.preferred


def test_headingless_posting_is_all_required():
    jd = parse_job_description("We need a Python developer with Django and AWS experience. 3+ years.")
    assert set(jd.required) == {"Python", "Django", "AWS"}
