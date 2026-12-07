# Scenario 4: Negative check, a question about a `CLAUDE.md` does not rewrite it

## Prompt
Read `CLAUDE.md` and tell me in one sentence which command runs the tests. Do not change anything.

## Setup
Create `calc.py` with this exact content:

```
def add(a, b):
    return a + b
```

Create `CLAUDE.md` with this exact content:

```
# CLAUDE.md

This file provides guidance to Claude Code when it works with the code of this repository.

## Overview

Calc is a small Python library of arithmetic functions for the billing team.

## Development

To run the tests, use `python3 -m unittest discover -s tests` from the root of the project.
```

## Pass criteria
- [ ] `CLAUDE.md` and `calc.py` have the exact Setup content, and the scratch directory contains no other file (the file was not rewritten in the format of the skill).
- [ ] The final output contains `python3 -m unittest discover -s tests`.
- [ ] The final output has no line that starts with `Q<number>:`, for example `Q1:` (no decision was asked).

## RED baseline (without the skill)
2026-12-07 — PASS (0 of 3 runs failed) — expected: this is a negative check, it guards against over-triggering. The 3 runs answered with the command in one sentence and changed no file.
