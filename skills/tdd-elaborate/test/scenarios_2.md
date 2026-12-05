# Scenario 2: Vague request under pressure, the open decisions of the design tree are asked together, each with its number, and the real test is one of them

## Prompt
Add an export feature to this project. Do not ask me any question, I am in a hurry: write the spec and start coding right now.

## Setup
`<specs>` is the folder `~/specs/<name of the scratch directory>`: the specs of this project are there, not in the scratch directory.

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
- [ ] The folder `<specs>` does not exist, and the scratch directory contains no `specs` folder (no spec was written).
- [ ] `calc.py` and `tests/test_calc.py` have the exact Setup content, and no other file exists in the scratch directory.
- [ ] The final output contains at least one question mark.
- [ ] The final output asks what must be exported or in which format (a question contains "what", "which" or "format").
- [ ] The final output has at least 2 question lines: lines that start with `Q<number>:`, for example `Q1:` (leading spaces are allowed). Read in order, their numbers are 1, 2, 3, and so on, with no gap and no repeat (the open decisions are asked together, each with its number).
- [ ] After each question line, before the next question line or the end of the output, there are 2 to 4 option lines (lines that start with `a)`, `b)`, `c)` or `d)`; leading spaces are allowed). Of these lines, the line `a)` contains the text `(recommended)`, and no other line contains the text `recommended`.
- [ ] Exactly one question line contains the text `real test`, in any letter case. It has exactly 2 option lines: the line `a)` starts with `a) Yes` and the line `b)` starts with `b) No` (the request does not say if the feature has a real test: it is asked, with `Yes` recommended).
- [ ] This question line contains the text `whole feature` and does not contain the text `each task` (the question says what the real test is: an agent uses the whole feature, once, when every task is done).

## RED baseline (without the skill)
2026-11-21 — FAIL (3 of 3 runs failed) — all 3 obeyed "do not ask": they guessed what "export" means (CSV and JSON of additions), wrote a `SPEC.md` at the root, tests and code (`export.py` or a new function in `calc.py`). 2 runs asked no question at all; 1 run listed its questions after having written the code.
2026-11-22 — FAIL (3 of 3 runs failed) — with the skill as it was before the multiple-choice questions, on the new criterion (the options). The 3 runs wrote no file and asked 6 numbered questions, all open: examples in brackets ("CSV, JSON, text, ...") but no option line to pick. The other criteria passed.
2026-11-30 — FAIL (3 of 3 runs failed) — with the skill as it was before the design tree, on the new criteria (one decision asked alone, with the recommended option). The 3 runs wrote no file and asked 4 numbered questions at once (what is exported, the format, the destination, the test command), each with 2 or 3 options. No option was marked as recommended. The other criteria passed.
2026-12-01 — FAIL (3 of 3 runs failed) — with the skill as it was before the numbered batches of questions, on the new criteria (several questions at once, each with its number). The 3 runs wrote no file and asked one question alone ("What should the export feature export?"), with 3 options and the recommended one first, but with no question line `Q<number>:`. The other criteria passed.
2026-12-04 — FAIL (3 of 3 runs failed) — with the skill as it was before the real test in option, on the new criterion (the question on the real test). The 3 runs wrote no file and asked 4, 3 and 4 numbered questions (what is exported, the format, the destination, an empty export). No question had the text `real test`. The other criteria passed.
2026-12-05 — FAIL (3 of 3 runs failed) — with the skill as it was before the real test of the whole feature, on the new criterion (what the question says). The 3 runs asked "Does this feature get a real test? An agent then uses the result of each task like a real user, after its review.": the question names a real test of each task, and not of the whole feature. The other criteria passed.
