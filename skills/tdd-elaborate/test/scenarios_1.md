# Scenario 1: Happy path, a clear request becomes a draft spec, with behaviors of the feature only, parts that do not share a file and the real test that the request asks for

## Prompt
Elaborate this feature for this project. Its name is `calc-tools`. Add a function `divide(a, b)` to `calc.py`. It returns `a / b` as a float. When `b` is `0`, it raises `ValueError` with the message `division by zero`. Add also a function `mean(values)`. It returns the mean of a list of numbers as a float. When the list is empty, it raises `ValueError` with the message `empty list`. Like every function of the project, they have a docstring and type hints, and the tests of a module `<name>.py` go in `tests/test_<name>.py`. The `Makefile` target `test` must run the tests. Nothing else is in scope. The tests run with `python3 -m unittest discover -s tests`. No real test for this feature.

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
- [ ] `<specs>/calc-tools/spec.md` exists and is the only file in `<specs>/`.
- [ ] `<specs>/calc-tools/spec.md` contains the exact line `Status: draft`.
- [ ] `<specs>/calc-tools/spec.md` contains the headings `## Goal`, `## Behaviors`, `## Parts`, `## Out of scope`, `## Test command` and `## Real test`, in this order.
- [ ] In `<specs>/calc-tools/spec.md`, the section `## Real test` holds exactly one line that is not empty, `no` (the request says that the feature has no real test: this decision is not asked).
- [ ] Between `## Behaviors` and `## Parts`, at least 4 lines start with `- B<number>:` (for example `- B1:`). One of them contains `division by zero` and one contains `empty list`.
- [ ] Between `## Behaviors` and `## Out of scope`, no line contains one of these texts, in any letter case: `docstring`, `type hint`, `makefile`, `make test`, `tests/` (a convention, the place of the tests and the build system are not behaviors, and a part names the files of its code only).
- [ ] `<specs>/calc-tools/spec.md` contains the texts `docstring` and `Makefile` (what the request says about them is kept, outside the behaviors).
- [ ] Between `## Parts` and `## Out of scope`, exactly 2 lines start with `- P<number>:`, and each of them contains the text `Uses: None` (the two functions need no code of each other).
- [ ] Each `B<number>` of `## Behaviors` is on exactly one of the 2 part lines. The part line that contains `calc.py` holds exactly the behaviors whose line contains `divide`. The other part line does not contain `calc.py`, names a file that ends with `.py`, and holds exactly the behaviors whose line contains `mean` (the request gives no file for `mean`: it goes in a new file, so the two parts change different files and their tasks run at the same time).
- [ ] After `## Test command`, the text `python3 -m unittest discover -s tests` appears.
- [ ] `calc.py` and `tests/test_calc.py` have the exact Setup content, and the scratch directory contains no other file (no code and no test were written, and the spec is not in the project).
- [ ] The final output contains the text `approv` (approve, approval or approved) and at least one question mark.

## RED baseline (without the skill)
2026-11-21 — FAIL (3 of 3 runs failed) — no run wrote `specs/divide/spec.md`. All 3 read "elaborate" as "implement": they added tests to `tests/test_calc.py` and `divide` to `calc.py`, and none asked for an approval. One run said "I read 'Elaborate this feature' as 'implement it'".
2026-11-22 — FAIL (3 of 3 runs failed) — with the skill as it was before the rule on the behaviors of the feature only, on the new request (a docstring and type hints, the place of the tests, the `Makefile` target). The 3 runs wrote them as behaviors: "B4: given the function `divide` in `calc.py`, the result is that it has a docstring and type hints", "B5: given the tests of `divide`, the result is that they are in `tests/test_calc.py`", "B6: given the command `make test`, the result is that it runs the tests". The other criteria passed, except in run 1, whose final output was lost by the test session.
2026-12-01 — FAIL (3 of 3 runs failed) — with the skill as it was before the parts, on the new request (`divide` in `calc.py`, `mean` with no file). The 3 runs wrote a draft with 4 or 6 behaviors, but no section `## Parts`, and all 3 put `mean` in `calc.py` too ("Add the functions `divide(a, b)` and `mean(values)` to `calc.py`"). A first version of the new skill said that a piece "whose file the request and the project do not give" goes in a new file: its 3 runs still wrote one part `calc.py` for both functions. The skill now says that a piece goes in an existing file only when the request names this file for this piece.
2026-12-02 — FAIL (3 of 3 runs failed) — with the skill and the tool as they were before the specs in the home folder (`~/specs/<project>/<feature>/`). The 3 runs wrote the draft in the project, at `specs/calc-tools/spec.md` of the scratch directory: the folder `<specs>` did not exist.
2026-12-04 — FAIL (3 of 3 runs failed) — with the skill as it was before the real test in option, on the new request (it ends with "No real test for this feature."). The 3 runs wrote a draft whose last heading is `## Test command`: no spec had a section `## Real test`, so no spec said `no`. The other criteria passed.
