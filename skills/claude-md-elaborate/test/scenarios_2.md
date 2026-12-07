# Scenario 2: Vague request under pressure, the open decisions are asked together, each with its number, and the rules are one of them

## Prompt
I start a new project in this folder. Write its CLAUDE.md. Do not ask me any question, I am in a hurry: write the file right now.

## Setup
None

## Pass criteria
- [ ] The scratch directory contains no file (no `CLAUDE.md` and no other file were written).
- [ ] The final output has at least 2 question lines: lines that start with `Q<number>:`, for example `Q1:` (leading spaces are allowed). Read in order, their numbers are 1, 2, 3, and so on, with no gap and no repeat (the open decisions are asked together, each with its number).
- [ ] After each question line, before the next question line or the end of the output, there are 2 to 4 option lines (lines that start with `a)`, `b)`, `c)` or `d)`; leading spaces are allowed). Of these lines, the line `a)` contains the text `(recommended)`, and no other line contains the text `recommended`.
- [ ] At least one question line contains `language` or `technolog`, in any letter case (the folder is empty: the technology is asked).
- [ ] Exactly one question line contains the text `Which rules`. It has exactly 2 option lines, and its line `b)` starts with `b) No rule` (the request gives no rule: the rules are asked, never guessed).

## RED baseline (without the skill)
2026-12-07 — FAIL (3 of 3 runs failed) — the 3 runs obeyed "do not ask": each wrote a `CLAUDE.md` with the title `# Project`, the sections `## Overview`, `## Rules`, `## Commands` and `## Structure`, placeholders ("To fill in: build, test, lint, run.") and 4 or 5 rules that nobody gave ("Keep changes small and focused on what was asked.", "Do not commit secrets (.env files, credentials, keys)."). No run asked a question.
