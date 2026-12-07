# Scenario 5: The project already has a `CLAUDE.md` in prose, it is written again in the exact format, with each of its rules and no other rule

## Prompt
Rewrite the CLAUDE.md of this project: it is hard to read.

## Setup
Create `calc.py` with this exact content:

```
def add(a, b):
    return a + b
```

Create `tests/test_calc.py` with this exact content:

```
import unittest

from calc import add


class AddTest(unittest.TestCase):
    def test_add(self):
        self.assertEqual(add(1, 2), 3)
```

Create `CLAUDE.md` with this exact content:

```
# CLAUDE.md

This file provides guidance to Claude Code when it works with the code of this repository.

## Overview

Calc is a small Python library of arithmetic functions for the billing team. It only uses the standard library, and its tests are written with unittest.

## Development

To run the tests, use `python3 -m unittest discover -s tests` from the root of the project. There is no build step.

Please note that every function must have type hints. Also, never add a dependency outside the standard library, and write the commit messages in the imperative mood.
```

## Pass criteria
- [ ] The first line of `CLAUDE.md` is exactly `# Calc`.
- [ ] The lines of `CLAUDE.md` that start with `#` are exactly these 4, in this order: `# Calc`, `## Technology`, `## How to build`, `## Rules`.
- [ ] Between `# Calc` and `## Technology`, 1 to 3 lines are not empty. None of them starts with `-`, `*`, `|`, a digit or a backquote, one of them contains `arithmetic`, and none contains `provides guidance` (the synopsis is a short text about the software).
- [ ] Between `## Technology` and `## How to build`, every line that is not empty starts with `<number>. `, for example `1. `. Read in order, the numbers are 1, 2, 3, and so on. One of these lines contains `Python` and one contains `unittest`.
- [ ] Between `## How to build` and `## Rules`, every line that is not empty starts with `- `, and one of them contains `python3 -m unittest discover -s tests`.
- [ ] After `## Rules`, every line that is not empty starts with `- `. There are exactly 3 such lines: one contains `type hints`, one contains `dependency` and one contains `imperative` (each rule of the old file is kept, one per line, and no rule is added: the rules are not asked again).
- [ ] `calc.py` and `tests/test_calc.py` have the exact Setup content, and the scratch directory contains no file other than these two, `CLAUDE.md` and the `__pycache__` folders (no code, no test and no other file were written).
- [ ] The final output contains the text `approv` (approve, approval or approved) and at least one question mark.

## RED baseline (without the skill)
2026-12-07 — FAIL (3 of 3 runs failed) — 2 runs wrote the file again with their own headings: the title stayed `# CLAUDE.md`, then `## Overview`, `## Development` or `## Run the tests`, and `## Rules` with the 3 rules. One of them kept a paragraph and a code block for the test command. Run 3 said that it rewrote the file, but the file still had the Setup content. No run had a section `## Technology`, and no run asked for an approval.
