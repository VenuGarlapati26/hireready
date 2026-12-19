# Changelog

## Unreleased

* 20 new skills in the lexicon (now 200+), including Elixir, Haskell, Supabase, Prisma, OpenTelemetry, Fivetran, NetSuite and QuickBooks. Thanks @5UM-4N (#13, fixes #1).
* `hireready track export --format markdown` exports your applications as a Markdown table. Thanks @dongheun89 (#14).
* New Claude Code skill `linkedin-review`, bringing the pack to 8 skills. Thanks @dongheun89 (#15).
* Job descriptions written in Spanish: section headings and years of experience are recognized. Thanks @dongheun89 (#17).

## 0.1.1 — 2026-12-10

* New low-severity ATS check `plain-text-symbols`: flags graphical skill ratings (runs of ●●●○○ or ★★★☆☆) and lines that are only contact icons, which applicant tracking systems can't read. Thanks to @jwalith4418-Mj (#7, fixes #3).

## 0.1.0 — 2026-12-10

First release.

* `hireready scan`, `match`, `ats`, `bullets` and `skills` commands. Text, JSON and Markdown output.
* Reads .txt, .md, .docx (no dependencies) and .pdf (`[pdf]` extra). Detects tables, text boxes, multi-column layouts, images, header-only contact details and Word bullet lists in .docx.
* Skill lexicon with ~190 skills and aliases, with careful handling of ambiguous words (Go, R, C, Swift, Spring…).
* Job-description parsing: required vs preferred skills, years of experience, degree, title.
* Experience estimation from date ranges, merging overlapping roles.
* Local application tracker (`hireready track`), stored as CSV.
* Claude Code plugin with 7 skills: job-match, tailor-resume, ats-check, bullet-rewriter, cover-letter, interview-prep, application-tracker.
