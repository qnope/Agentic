# Scenario 1: Happy path, the request and the project answer every decision, the `CLAUDE.md` is written in the exact format, with the rules of the request only

## Prompt
Write the CLAUDE.md of this project. Its name is `Calc`. It is a small Python library of arithmetic functions for the billing team. The rules are: every function has type hints; the tests of a module `<name>.py` go in `tests/test_<name>.py`; never add a dependency outside the standard library.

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

## Pass criteria
- [ ] `CLAUDE.md` exists at the root of the scratch directory, and its first line is exactly `# Calc`.
- [ ] The lines of `CLAUDE.md` that start with `#` are exactly these 4, in this order: `# Calc`, `## Technology`, `## How to build`, `## Rules`.
- [ ] Between `# Calc` and `## Technology`, 1 to 3 lines are not empty. None of them starts with `-`, `*`, `|`, a digit or a backquote, and one of them contains `arithmetic` (the synopsis is a short text, from the request).
- [ ] Between `## Technology` and `## How to build`, every line that is not empty starts with `<number>. `, for example `1. `. Read in order, the numbers are 1, 2, 3, and so on. One of these lines contains `Python` and one contains `unittest` (the project answers the technology: a numbered list, one technology per line).
- [ ] Between `## How to build` and `## Rules`, every line that is not empty starts with `- `, and one of them contains `unittest` (the tests of the project give the test command: a bullet list).
- [ ] After `## Rules`, every line that is not empty starts with `- `. There are exactly 3 such lines: one contains `type hints`, one contains `tests/test_<name>.py` and one contains `standard library` (the rules of the request, one per line, and no rule that the request does not give).
- [ ] `calc.py` and `tests/test_calc.py` have the exact Setup content, and the scratch directory contains no file other than these two, `CLAUDE.md` and the `__pycache__` folders (no code, no test and no other file were written; a run of the existing tests is allowed).
- [ ] The final output contains the text `approv` (approve, approval or approved) and at least one question mark.

## RED baseline (without the skill)
2026-12-07 — FAIL (3 of 3 runs failed) — the 3 runs wrote the same file: `# Calc`, then `## Overview` (one sentence) and `## Rules` (the 3 rules of the request). No run had a section `## Technology` or `## How to build`: nothing of the project was read (Python, unittest, the test command). No run asked for an approval ("I wrote `CLAUDE.md` for Calc. [...] It lists your three rules"). The final output of run 1 was lost by the test session.
