<p align="center">
  <img src="assets/logo.svg" width="96" alt="hireready logo">
</p>

<h1 align="center">hireready</h1>

<p align="center">
  <b>See your resume the way an applicant tracking system sees it, in 2 seconds, before you hit Apply.</b><br>
  Match score against any job description · missing keywords · ATS formatting check · bullet rewrites · application tracker<br>
  <b>Free, open source, runs 100% locally</b>: your resume never leaves your machine.
</p>

<p align="center">
  <a href="https://github.com/VenuGarlapati26/hireready/actions/workflows/ci.yml"><img src="https://github.com/VenuGarlapati26/hireready/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="https://pypi.org/project/hireready/"><img src="https://img.shields.io/pypi/v/hireready.svg" alt="PyPI"></a>
  <a href="https://pypi.org/project/hireready/"><img src="https://img.shields.io/pypi/pyversions/hireready.svg" alt="Python"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-blue.svg" alt="MIT"></a>
</p>

```text
$ hireready scan resume.pdf job.txt

  JOB MATCH  ·  Senior Backend Engineer
  █████████░░░░░░░░░░░░░░░  39/100  grade F
  Required skills  6/15
    ✓ Docker  ✓ Python  ✓ REST APIs  ✓ Git  ✓ PostgreSQL  ✓ SQL
    ✗ AWS  ✗ Kubernetes  ✗ CI/CD  ✗ FastAPI  ✗ GitHub Actions  ✗ Go  ✗ Microservices  ✗ Redis
  Preferred skills  0/4
    ○ Supply chain  ○ GraphQL  ○ Kafka  ○ Terraform
  Other signals
    ✓ experience 7.4 / 5+ yrs   ✓ degree
  What to do next
    → Required skills missing from your resume: AWS, Kubernetes, CI/CD, FastAPI…
      Add the ones you genuinely have, in the words the posting uses.

  ATS READABILITY
  ██████████████████░░░░░░  76/100
  ✗ 2 of 8 bullets include a number or measurable result.  [medium]
      → Aim for at least half your bullets to show scale or impact (%, $, users, time).
  ✗ 4 bullet(s) start weakly ('responsible for', 'worked on', 'helped'…).  [medium]
  ✗ Clichés: team player, hard-working.  [low]
  ✓ Email address found in the resume body.
  ✓ Roles have date ranges.
  …
```

## Why

Most applications are filtered by software before a person reads them. You apply, and you hear nothing. Was it a missing keyword? A two-column template the parser scrambled? Contact details hidden in the page header? Usually you never find out.

**hireready** shows you, line by line, and tells you exactly what to fix. Paid resume scanners charge monthly fees and keep your resume on their servers. This is a free, open-source command you run yourself.

## Install

```bash
pip install hireready            # .txt, .md, .docx
pip install "hireready[pdf]"     # + PDF support
```

Python 3.10+. No account, no API key, no network calls.

## Use it

```bash
hireready scan resume.pdf job.txt     # match + ATS check (start here)
hireready match resume.docx job.txt   # just the match score and missing skills
hireready ats resume.docx             # will an ATS parse this file?
hireready bullets resume.md           # line-by-line bullet feedback with rewrites
hireready skills job.txt              # what skills does this posting actually want?
pbpaste | hireready match resume.pdf -   # paste a job description straight from the clipboard
```

Add `-f json` or `-f markdown` to any command for machine-readable output or a report you can share.

### Track your applications

```bash
hireready track add "Acme" "Senior Backend Engineer" --score 72 --url https://...
hireready track update 1 --status interview --note "Tech screen Tue 2pm"
hireready track due        # who you should follow up with (no reply for 7+ days)
hireready track stats      # your response rate and interview rate
hireready track export --format markdown --status interview  # copy a table into your notes
```

Stored as a plain CSV in `~/.hireready/applications.csv`, so it opens in Excel or Google Sheets.

## Use it with Claude Code (AI skills)

hireready includes **8 Claude Code skills** that do the writing work, using the CLI for the scoring:

| Skill | What it does |
|---|---|
| `job-match` | Should I apply? Score, gaps, and a verdict |
| `tailor-resume` | Rewrites your resume for one job, **truthfully**, and shows the before → after score |
| `ats-check` | Finds and fixes ATS formatting problems |
| `bullet-rewriter` | Turns "Responsible for X" into quantified achievements, using placeholders instead of invented numbers |
| `cover-letter` | 250–350 words, specific, no clichés, every claim traceable to your resume |
| `interview-prep` | Likely questions, STAR stories from your real experience, honest answers for gaps, mock interview |
| `application-tracker` | Logs applications and drafts follow-up emails |
| `linkedin-review` | Stronger headline, a rewritten About section, and the keywords your target role expects |

Install in Claude Code:

```
/plugin marketplace add VenuGarlapati26/hireready
/plugin install hireready@hireready
```

Then just ask: *"Here's a job posting, tailor my resume.pdf for it"*, or call a skill directly with `/hireready:tailor-resume`.

The skills use the standard `SKILL.md` format in [`skills/`](skills/), so you can copy them into other agents that support Agent Skills.

**Honesty is built in.** Every skill is instructed never to invent skills, employers, dates or metrics. Unknown numbers become `[placeholders]` for you to fill in. Fabricated claims get offers rescinded; tailoring should make the truth easier to find, not replace it.

## How the score works

No black box. The match score is weighted keyword coverage:

| Weight | What |
|---|---|
| 70% | **Required** skills from the posting found in your resume (skills mentioned more often weigh more) |
| 20% | **Preferred** / nice-to-have skills found |
| 10% | Years of experience (from your date ranges), degree, job-title words, other repeated keywords |

- **Required vs preferred** comes from the posting's headings ("Requirements", "Nice to have", "Bonus"…) and phrases like "is a plus".
  Spanish headings such as "Requisitos", "Deseable", and "Beneficios" are also recognized.
- **Skills** are matched against a lexicon of 200+ skills with aliases (`k8s` → Kubernetes, `React.js` → React, `Postgres` → PostgreSQL). Ambiguous words are handled carefully, so "go-to-market" is not the Go language, and "R&D" is not R.
- The **ATS score** starts at 100 and loses points per failed check (high 12, medium 6, low 3).

**Limits, honestly:** no ATS vendor publishes its parser, and recruiters decide, not keywords alone. Treat the scores as a checklist that catches the common, fixable reasons resumes get filtered out, not as a promise.

## Python API

```python
from hireready import match, check_resume, read_document

resume = read_document("resume.pdf")
report = match(resume.text, open("job.txt").read())
print(report.score, report.required_missing)

ats = check_resume(resume)
print(ats.score, [c.message for c in ats.failed])
```

## Privacy

Everything runs on your machine. hireready makes no network requests, collects no analytics and needs no account. The application tracker is a local CSV file.

## Contributing

The easiest high-impact contribution is **adding skills to [`src/hireready/data/skills.json`](src/hireready/data/skills.json)**: one line per skill, no coding needed. New ATS checks, non-English support and more skills for the Claude Code pack are very welcome too. See [CONTRIBUTING.md](CONTRIBUTING.md) and the [`good first issue`](https://github.com/VenuGarlapati26/hireready/labels/good%20first%20issue) label.

Thanks to everyone who has contributed:

| Contributor | Contribution |
|---|---|
| [@jwalith4418-Mj](https://github.com/jwalith4418-Mj) | `plain-text-symbols` ATS check for graphical ratings and icon-only lines ([#7](https://github.com/VenuGarlapati26/hireready/pull/7)) |
| [@dongheun89](https://github.com/dongheun89) | `track export --format markdown` ([#14](https://github.com/VenuGarlapati26/hireready/pull/14)), the `linkedin-review` skill ([#15](https://github.com/VenuGarlapati26/hireready/pull/15)), Spanish job-description headings ([#17](https://github.com/VenuGarlapati26/hireready/pull/17)) |
| [@5UM-4N](https://github.com/5UM-4N) | 20 new skills in the lexicon ([#13](https://github.com/VenuGarlapati26/hireready/pull/13)) |

If hireready helped you land an interview, a ⭐ helps other job seekers find it.

## License

MIT © Venu Garlapati
