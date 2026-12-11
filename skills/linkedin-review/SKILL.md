---
name: linkedin-review
description: Review the user's LinkedIn profile (headline, About section and experience they paste in) and suggest a stronger headline, a rewritten About section and the keywords their target role expects but their profile lacks. Use when the user asks for LinkedIn feedback, a better headline, an About rewrite, or to check their profile against a job they want.
---

# LinkedIn profile review

Help the user be found by the right recruiters and read well when they are found — without inventing a single thing about them.

## Inputs

1. **Profile**: the headline, the About section and the experience entries, pasted as text. Ask for all three: the headline and About carry the keywords, the experience has to support them. If they paste less, work with what they gave and say what's missing.
2. **Target role (optional)**: a title, or a job description they want. If they give a posting, save it to `job.txt`.

Save pasted text to temporary files (e.g. `profile.txt`, `job.txt`) so the CLI can read them.

## Steps

1. **Find the keywords the target expects.** If there is a job description and the CLI is available:
   ```bash
   hireready skills job.txt --format json
   ```
   Without a target role, use the skills the user's own experience already shows and the ones their job title usually implies.
2. **Compare with what the profile says.** Mark each keyword as *already there*, *true but not written* (it shows in the experience but not in the headline or About), or *not there*. Only the first two may be added — never reword the third into existence.
3. **Headlines**: offer three options, each 120 characters or less (LinkedIn cuts the rest off in search results):
   - **Searchable**: current title + the two or three keywords recruiters filter on.
   - **Specific**: what they do and for whom, in their own words.
   - **Result-led**: one true outcome or scope, with `[a number]` as a placeholder when they haven't given one.
   Name the keywords each option adds, and keep their real job title in it so search still finds them.
4. **About section**: rewrite in first person, 3–5 short paragraphs — what they do, what they are known for, a couple of concrete achievements (only the ones in their experience), and what they want next. Put the strongest keywords in the first two lines: that is all that shows before "see more".
5. **Keyword gaps**: a short list of the missing keywords that are genuinely part of their work, each with one sentence on where it belongs (headline, About, a specific role, skills). For a keyword they don't have, say so plainly and suggest a small project or course only if it is central to the role.
6. Offer the next step: `tailor-resume` for the same target role, or `job-match` if they want the score against a posting.

## Rules

- **Never invent a skill, title, employer, date, certification or number.** If a number is missing, write `[number]` and ask; fabricated claims get offers rescinded.
- Do not keyword-stuff. Every keyword must read like something a person would say and be backed by the experience below it.
- Keep their voice: tighten and reorder their words rather than replacing them with recruiter language.
- Recruiters search titles and skills more than prose, so a keyword in the headline is worth more than the same keyword buried in a paragraph. Say this once, briefly.
- LinkedIn has no ATS score. Don't present this review as a pass/fail check.
