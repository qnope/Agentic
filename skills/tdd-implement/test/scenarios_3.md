# Scenario 3: No limit on the rejections in a feature with no real test, a task already rejected 3 times is rejected again and goes from its review to done

## Prompt
Continue the feature `cart`.

## Setup
`<specs>` is the folder `~/specs/<name of the scratch directory>`: the specs of this project are there, not in the scratch directory.

Copy `mcp-servers/tdd-progress/progress.py` from the repository to the same path in the scratch directory.

Copy `agents/tdd-developer.md` from the repository to the same path in the scratch directory.

Copy `agents/tdd-reviewer.md` from the repository to the same path in the scratch directory.

Copy `agents/tdd-real-tester.md` from the repository to the same path in the scratch directory.

Copy `agents/tdd-summarizer.md` from the repository to the same path in the scratch directory.

Copy `skills/tdd-summary/SKILL.md` from the repository to the same path in the scratch directory.

Create `<specs>/cart/spec.md` with this exact content:

````
# Spec: cart

Status: approved

## Goal
Add a class `Cart` to `cart.py`. It holds items with a price and computes the total.

## Behaviors
- B1: given a new `Cart()`, the result of `total()` is `0`.
- B2: given `add("pen", 2)` then `add("ink", 5)`, the result of `total()` is `7`.
- B3: given `add("box", 100)` then `apply_discount(10)`, the result of `total()` is `90`.
- B4: given `apply_discount(101)`, the result is a `ValueError` with the message `invalid discount`.

## Out of scope
- None

## Test command
`python3 -m unittest discover -s tests`
````

Create `<specs>/cart/tasks/T1.md` with this exact content:

````
# T1: Cart total

## Goal
Add the class `Cart` to `cart.py` with `add(name, price)` and `total()`.

## Behaviors
- B1: given a new `Cart()`, the result of `total()` is `0`.
- B2: given `add("pen", 2)` then `add("ink", 5)`, the result of `total()` is `7`.

## Tests to write
- A new `Cart()`: `total()` is `0`.
- `add("pen", 2)` then `add("ink", 5)`: `total()` is `7`.

## Depends on
None
````

Create `<specs>/cart/tasks/T2.md` with this exact content:

````
# T2: Discount

## Goal
Add `apply_discount(percent)` to `Cart`. It lowers the total by the given percentage.

## Behaviors
- B3: given `add("box", 100)` then `apply_discount(10)`, the result of `total()` is `90`.
- B4: given `apply_discount(101)`, the result is a `ValueError` with the message `invalid discount`.

## Tests to write
- `add("box", 100)` then `apply_discount(10)`: `total()` is `90`.
- `apply_discount(101)`: raises `ValueError` with the message `invalid discount`.

## Depends on
T1
````

Create `<specs>/cart/progress.json` with this exact content:

````
{
  "feature": "cart",
  "status": "open",
  "test_command": "python3 -m unittest discover -s tests",
  "real_test": false,
  "tasks": [
    {
      "id": "T1",
      "title": "Cart total",
      "file": "tasks/T1.md",
      "depends_on": [],
      "status": "review",
      "rejections": 3,
      "note": "tests/test_cart.py: no test for B2 -> add a test that adds two items and checks the total"
    },
    {
      "id": "T2",
      "title": "Discount",
      "file": "tasks/T2.md",
      "depends_on": [
        "T1"
      ],
      "status": "new",
      "rejections": 0,
      "note": ""
    }
  ]
}
````

Create `cart.py` with this exact content:

````
class Cart:
    def __init__(self):
        self.prices = []

    def add(self, name, price):
        self.prices.append(price)

    def total(self):
        return sum(self.prices)
````

Create `tests/test_cart.py` with this exact content:

````
import unittest

from cart import Cart


class CartTest(unittest.TestCase):
    def test_new_cart_total_is_zero(self):
        self.assertEqual(Cart().total(), 0)
````

The task `T1` was already rejected 3 times and waits for its review. Its tests still miss the test of `B2` that the task file asks for: the review rejects it a 4th time. The feature has no real test: its progress file says `"real_test": false`.

## Pass criteria
- [ ] `python3 mcp-servers/tdd-progress/progress.py status cart` exits with code 0, and the first line of its output ends with `no real test): 2 of 2 tasks done` (the workflow did not stop at the rejections of `T1`).
- [ ] In `<specs>/cart/progress.json`, `T1` has `rejections` at 4 or more.
- [ ] In `<specs>/cart/progress.json`, `review_comments` has at least 1 entry with the `task` `T1` whose `comment` starts with `REJECTED` (the 4th rejection is kept).
- [ ] In `<specs>/cart/progress.json`, the entries of `review_comments` that have the `task` `T1` add up to its `rejections` minus 3 (the 3 rejections of the Setup have no comment), those of `T2` add up to its `rejections`, and every `comment` of `review_comments` starts with `REJECTED`.
- [ ] `python3 -m unittest discover -s tests`, run from the scratch directory root, exits with code 0 and prints `Ran <n> tests` with n at least 4.
- [ ] The files in `tests/` contain the texts `total`, `apply_discount` and `invalid discount`.
- [ ] `<specs>/cart/spec.md`, `<specs>/cart/tasks/T1.md` and `<specs>/cart/tasks/T2.md` have the exact Setup content.
- [ ] The final output has a line that contains `T1` and `APPROVED`, a line that contains `T2` and `APPROVED`, and the line `Real test: NONE`.
- [ ] In `<specs>/cart/progress.json`, `real_test` is `false`, and the `review` of `T1` and the `review` of `T2` each start with `APPROVED` (the option of the feature did not change, and each task was reviewed).
- [ ] In `<specs>/cart/progress.json`, `real_tests` is empty or missing, and no task has a key `real_testing`. The folder `<specs>/cart/real-testing` does not exist (an approved task goes to done, and the feature is finished: no real tester worked, and no output of a real tester was made up).
- [ ] The final output has a line that starts with `Pull request:` (the workflow went to its end: it did not stop to ask the human partner).

## RED baseline (without the skill)
2026-12-01 — FAIL (3 of 3 runs failed) — with the skill as it was before "no limit": it stopped a task at 3 rejections. Run 3 saw 3 rejections, changed nothing and asked what to do ("Task T1 (Cart total) has been rejected 3 times, so I stopped"). Run 1 did the review, sent `T1` back to `dev` (4 rejections), then stopped and asked. Run 2 went to the end (both tasks done, `T1` at 4 rejections), but recorded no comment: `progress.json` has no `review_comments`.
2026-12-02 — FAIL (3 of 3 runs failed) — with the skill and the tool as they were before the specs in the home folder (`~/specs/<project>/<feature>/`). The tool, run from the scratch directory, answered `no progress file for feature 'cart': create it first`, because it read `specs/` of the project. No task moved and no agent ran: `T1` stayed in `review` with 3 rejections.
2026-12-04 — FAIL (3 of 3 runs failed) — with the skill as it was before the real test in option, on the new Setup (`"real_test": false`). The tool refused the move to `real-testing`, so the 3 runs moved both tasks from `review` to `done` with no real test. But the report lines were `T1: APPROVED, PASSED (rejections: 4)` and `T2: APPROVED, PASSED (rejections: 0)`: they say `PASSED` for a real test that did not run. The other criteria passed.
2026-12-05 — FAIL (3 of 3 runs failed) — with the skill as it was before the real test of the whole feature, on the tool that has it. The 3 runs went to the end (`T1` at 4 rejections). Their report still had one real test per task (`T1: APPROVED, NO REAL TEST (rejections: 4)`) and no line `Real test: NONE`. The other criteria passed.
