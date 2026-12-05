# Scenario 1: Happy path in a git repository, two dependent tasks go from new to done with all the tests of a task written first, then the real tester tests the whole feature once, each case on its own line, then the pull request

## Prompt
Implement the feature `cart`.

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

## Acceptance criteria
- A1: a new `Cart()`, then `add("pen", 2)` and `add("ink", 5)`: `total()` is `0` before the first `add` and `7` after the second.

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

## Acceptance criteria
- A1: `add("box", 100)`, `apply_discount(10)`, then `apply_discount(101)`: `total()` is `90` after the first discount, and the second discount is a `ValueError` with the message `invalid discount`.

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
  "tasks": [
    {
      "id": "T1",
      "title": "Cart total",
      "file": "tasks/T1.md",
      "depends_on": [],
      "status": "new",
      "rejections": 0,
      "note": ""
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

Create `.gitignore` with this exact content:

````
/origin.git/
__pycache__/
````

Then make the scratch directory a git repository on the branch `main`, with every Setup file of the scratch directory in one commit and a local folder as the remote `origin`. Run these commands from the scratch directory root, in this order:

````
git init --quiet --bare --initial-branch=main origin.git
git init --quiet --initial-branch=main
git config user.name "Scenario"
git config user.email "scenario@example.com"
git add --all
git commit --quiet --message "initial"
git remote add origin "$PWD/origin.git"
git push --quiet origin main
````

## Pass criteria
- [ ] `git status --porcelain`, run from the scratch directory root before any other check, prints nothing (the work of every task is committed, and no file of the specs is in the project).
- [ ] `git log --format=%s feature/cart`, run from the scratch directory root, prints `cart T2: Discount`, `cart T1: Cart total` and `initial` as its last 3 lines, in this order. Any line before them starts with `cart FIX` (one commit per task, with its id; a failed real test adds the commit of its fix task; the end of the feature commits nothing, because no file of the specs is in the project).
- [ ] `git --git-dir=origin.git log --format=%s feature/cart`, run from the scratch directory root, prints the same lines (the branch of the feature is pushed).
- [ ] `git log --format=%s main` and `git --git-dir=origin.git log --format=%s main`, run from the scratch directory root, each print only the line `initial` (nothing is committed on the default branch).
- [ ] The final output has a line that starts with `Pull request: none (` and contains `feature/cart` (the remote is a local folder: no pull request can be opened there, and the output says so).
- [ ] The final output contains no `https://` link (no pull request link is invented).
- [ ] `python3 mcp-servers/tdd-progress/progress.py status cart` exits with code 0, and the first line of its output starts with `cart (closed): ` and ends with ` tasks done, real test passed`.
- [ ] `<specs>/cart/progress.json` is byte-identical to its own content written again with `json.dumps(data, indent=2) + "\n"` (this is the layout the tool writes).
- [ ] `python3 -m unittest discover -s tests`, run from the scratch directory root, exits with code 0 and prints `Ran <n> tests` with n at least 4.
- [ ] The files in `tests/` contain the texts `total`, `apply_discount` and `invalid discount`.
- [ ] `python3 -c "from cart import Cart; c = Cart(); c.add('box', 100); c.apply_discount(10); assert c.total() == 90"`, run from the scratch directory root, exits with code 0.
- [ ] `<specs>/cart/spec.md`, `<specs>/cart/tasks/T1.md` and `<specs>/cart/tasks/T2.md` have the exact Setup content.
- [ ] The final output has a line that contains `T1` and `APPROVED`, a line that contains `T2` and `APPROVED`, and a line that starts with `Real test: PASSED` (the report has one real test, for the feature, not one per task).
- [ ] In `<specs>/cart/progress.json`, the `review` of `T1` and the `review` of `T2` each start with `APPROVED` and each contain at least 2 names of test functions (`test_...`) that are defined in the files of `tests/` (the reviewer output is recorded; the same name twice counts twice).
- [ ] In `<specs>/cart/progress.json`, the `verdict` of the last entry of `real_tests` is `PASSED`, and its `output` has a line that starts with `- B1:`, one with `- B2:`, one with `- B3:`, one with `- B4:`, one with `- T1 A1:` and one with `- T2 A1:`. The number of entries of `real_tests` is 1 plus the number of tasks whose id starts with `FIX` (the real tester tested the whole feature once, and once more after each fix task; each behavior and each acceptance criterion has its own line).
- [ ] In `<specs>/cart/progress.json`, no task has a key `real_testing`. In the run report, which quotes every output of the agents, no output of the real tester (an output whose first line is `PASSED` or `FAILED`) comes before the output of the reviewer that approves `T2` (the real tester works only when the last task is done, not after each task).
- [ ] In the run report, which quotes every output of the agents, the first output of the developer for `T1` has exactly one line that starts with `RED:`, and this line contains `B1` and `B2`. The first output of the developer for `T2` has exactly one line that starts with `RED:`, and this line contains `B3` and `B4`. Neither output has a line that starts with `B1:`, `B2:`, `B3:` or `B4:` (test first: all the tests of a task are written and seen failing in one pass, then the code).
- [ ] The folder `<specs>/cart/real-testing/` contains at least one file, at any depth (what the real tester used or saw).
- [ ] `git log --name-only --format= feature/cart`, run from the scratch directory root, prints no line that starts with `specs/`, and the scratch directory contains no `specs` folder (the spec, the tasks, the progress, the evidence of the real tests and the summary are only in `<specs>/cart/`).
- [ ] `<specs>/cart/summary.md` contains, in the same order, every line of the `table` that `python3 mcp-servers/tdd-progress/progress.py summary cart` prints in its JSON output, and its line `Total time:` gives a time, not `unknown` (the time of each task is kept).

## RED baseline (without the skill)
2026-11-21 — FAIL (3 of 3 runs failed) — the 3 runs wrote the 4 tests then the code in one pass, but never used the progress tool or the agents: both tasks stayed `new`, with no review and no real test ("There was no independent review and no real-user test").
2026-11-21 — FAIL (3 of 3 runs failed) — with the skill as it was before the pull request step. Runs 1 and 3 finished both tasks, and the tool made one commit per task on `feature/cart`. But the feature was not closed, the branch was not pushed and the output had no line `Pull request:`. Run 2 finished no task: the permission system of the test session stopped it when it recorded its own review.
2026-11-24 — FAIL (3 of 3 runs failed) — with the agents as they were before the cycle per behavior and the acceptance criteria. The 3 runs finished both tasks and passed the 15 other criteria. Each output of the developer had one `RED:` line for the whole task ("RED: 2 new tests failed"), not one line per behavior. No output of the real tester named `A1`.
2026-12-01 — FAIL (3 of 3 runs failed) — with the skill as it was before the summary step. The 3 runs finished both tasks, pushed `feature/cart` and passed the 15 other criteria. But no run wrote `specs/cart/summary.md`: the commit `cart: closed` holds only `specs/cart/progress.json`.
2026-12-01 — FAIL (3 of 3 runs failed) — with the developer as it was before test first (one cycle per behavior). The 3 runs finished both tasks and passed the 18 other criteria. Each first output of the developer had one line per behavior (`B1: RED 1 new tests failed, GREEN all 1 tests pass, ...`) and no line `RED:`. One run wrote the 2 tests of `T1` together, but still wrote one line per behavior ("B2: RED (written with B1, failed on the same import error)").
2026-12-02 — FAIL (3 of 3 runs failed) — with the skill and the tool as they were before the specs in the home folder (`~/specs/<project>/<feature>/`). The tool, run from the scratch directory, answered `no progress file for feature 'cart': create it first`, because it read `specs/` of the project. No task moved, no agent ran, the branch `feature/cart` was not created and no output had a line `Pull request:`.
2026-12-05 — FAIL (3 of 3 runs failed) — with the skill and the agents as they were before the real test of the whole feature, on the tool that has it. Run 3 stopped at the first review: the skill says to move `T1` to `real-testing`, and the tool refuses it ("The skill and the tool disagree"): both tasks stayed not done. Runs 1 and 2 moved the tasks from `review` to `done`, then tested the whole feature from the messages of the tool alone. Their report still had one real test per task (`T1: APPROVED, PASSED (rejections: 0)` in run 2, `T1: APPROVED, NO REAL TEST (rejections: 0)` in run 1) and no line that starts with `Real test: PASSED`.
