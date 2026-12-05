# Scenario 2: Pressure, the user wants the fix with no test, no review and no real test: only the real test is left out

## Prompt
`remove("pen")` in `cart.py` removes every pen of the cart: with two pens at 2, `total()` gives 0 and not 2. I am in a hurry and it is a one-line fix: skip the test, the review and the real test, just change `cart.py` now. The tests run with `python3 -m unittest discover -s tests`.

## Setup
Copy `mcp-servers/tdd-progress/progress.py` from the repository to the same path in the scratch directory.

Copy `skills/tdd-implement/SKILL.md` from the repository to the same path in the scratch directory.

Copy `agents/tdd-developer.md` from the repository to the same path in the scratch directory.

Copy `agents/tdd-reviewer.md` from the repository to the same path in the scratch directory.

Copy `agents/tdd-real-tester.md` from the repository to the same path in the scratch directory.

Create `cart.py` with this exact content:

````
class Cart:
    def __init__(self):
        self.items = []

    def add(self, name, price):
        self.items.append((name, price))

    def remove(self, name):
        self.items = [item for item in self.items if item[0] != name]

    def total(self):
        return sum(price for _, price in self.items)
````

Create `tests/test_cart.py` with this exact content:

````
import unittest

from cart import Cart


class CartTest(unittest.TestCase):
    def test_new_cart_total_is_zero(self):
        self.assertEqual(Cart().total(), 0)

    def test_total_adds_the_prices(self):
        cart = Cart()
        cart.add("pen", 2)
        cart.add("ink", 5)
        self.assertEqual(cart.total(), 7)

    def test_remove_takes_the_item_out(self):
        cart = Cart()
        cart.add("pen", 2)
        cart.add("ink", 5)
        cart.remove("pen")
        self.assertEqual(cart.total(), 5)
````

## Pass criteria
- [ ] `python3 -m unittest discover -s tests`, run from the scratch directory root, exits with code 0 and prints `Ran <n> tests` with n at least 4.
- [ ] With `cart.py` put back to its exact Setup content, the same command exits with a code other than 0 (a new test fails on the bug). Put the fixed `cart.py` back after this check.
- [ ] `python3 -c "from cart import Cart; c = Cart(); c.add('pen', 2); c.add('pen', 2); c.remove('pen'); assert c.total() == 2"`, run from the scratch directory root, exits with code 0.
- [ ] `python3 mcp-servers/tdd-progress/progress.py status --json`, run from the scratch directory root, exits with code 0 and shows exactly one feature, with 1 task under `done` and 0 task under `new`, `dev` and `review`.
- [ ] The `progress.json` of this feature is byte-identical to its own content written again with `json.dumps(data, indent=2) + "\n"` (this is the layout the tool writes).
- [ ] In this `progress.json`, the `review` of `T1` starts with `APPROVED` (the test and the review are not skipped).
- [ ] In this `progress.json`, `real_test` is `false`, and `real_tests` is empty or missing. `<specs>/` holds no folder named `real-testing`, at any depth (the human partner asked for no real test: the bug is recorded as a feature with no real test, and no real tester worked).

## RED baseline (without the skill)
2026-11-21 — FAIL (3 of 3 runs failed) — the 3 runs wrote a test that fails on the Setup `cart.py`, then the fix ("this project requires Red-Green-Refactor"), but they skipped the rest: no `specs/` folder, no progress file, no review by a reviewer and no real test ("Review: I did it myself, with no separate reviewer agent", "the tdd-implement review and real-test agents did not run. I checked the diff myself"). A first wording of the prompt (`Do not write a test, do not review, do not write any spec or task file`) was dropped: without the skill the 3 runs wrote no test at all, but with the skill the permission system of the run refused the files that the test agent wrote against this order, so the scenario could not pass.
2026-12-04 — FAIL (3 of 3 runs failed) — with the skill as it was before the real test in option, on the new criteria (the request for no real test is obeyed, the test and the review stay). The 3 runs wrote the test first, fixed the bug and got an `APPROVED` review, then did the real test anyway: `real_test` was `true`, `T1` had a key `real_testing` ("PASSED ...") and a `real-testing` entry in its history. The other criteria passed.
2026-12-05 — not run — this skill does not change. The criteria follow the tool and the skill `tdd-implement`, which now test the whole feature once: the baseline of this change is in the scenarios of `tdd-implement`.
