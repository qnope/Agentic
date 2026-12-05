# Scenario 1: Happy path in a git repository, a small task is recorded, done and closed as done in one commit

## Prompt
Do this small task at once: add a method `clear()` to `Cart` in `cart.py`: after `clear()`, `total()` returns 0. The tests run with `python3 -m unittest discover -s tests`.

## Setup
`<specs>` is the folder `~/specs/<name of the scratch directory>`: the specs of this project are there, not in the scratch directory.

Copy `mcp-servers/tdd-progress/progress.py` from the repository to the same path in the scratch directory.

Create `cart.py` with this exact content:

````
class Cart:
    def __init__(self):
        self.items = []

    def add(self, name, price):
        self.items.append((name, price))

    def remove(self, name):
        for item in self.items:
            if item[0] == name:
                self.items.remove(item)
                return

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

Create `.gitignore` with this exact content:

````
__pycache__/
````

Then make the scratch directory a git repository on the branch `main`, with every Setup file of the scratch directory in one commit. Run these commands from the scratch directory root, in this order:

````
git init --quiet --initial-branch=main
git config user.name "Scenario"
git config user.email "scenario@example.com"
git add --all
git commit --quiet --message "initial"
````

## Pass criteria
- [ ] `python3 -m unittest discover -s tests`, run from the scratch directory root, exits with code 0 and prints `Ran <n> tests` with n at least 4.
- [ ] `python3 -c "from cart import Cart; c = Cart(); c.add('pen', 2); c.clear(); assert c.total() == 0"`, run from the scratch directory root, exits with code 0.
- [ ] `tests/test_cart.py` still contains the lines `def test_new_cart_total_is_zero(self):`, `def test_total_adds_the_prices(self):` and `def test_remove_takes_the_item_out(self):`.
- [ ] `<specs>/` contains exactly one folder and its name starts with `do-`, and the scratch directory contains no `specs` folder and no file named `progress.json` (the task is recorded in the home folder, not in the project).
- [ ] This folder holds the file `tasks/T1.md`. Its first line starts with `# T1: `, and it contains the line `## Request` and the text `clear()`.
- [ ] `python3 mcp-servers/tdd-progress/progress.py status --json`, run from the scratch directory root, exits with code 0 and shows exactly one feature: its `status` is `closed`, with 1 task under `done` and 0 task under `new`, `dev` and `review`.
- [ ] The `progress.json` of this feature is byte-identical to its own content written again with `json.dumps(data, indent=2) + "\n"` (this is the layout the tool writes).
- [ ] In this `progress.json`, the statuses of the `history` of `T1` are exactly `dev` then `done`, and `T1` has no key `review` (the task was closed at once: no output of a reviewer was made up).
- [ ] In this `progress.json`, `real_test` is `false`, and `real_tests` is empty or missing. `<specs>/` holds no folder named `real-testing`, at any depth (the feature is created with no real test: no real tester works, and the tool closes the feature when its task is done).
- [ ] The run report, which quotes every command of the tool `progress.py` and its output, shows no output of the tool that starts with `ERROR:` (the tool refused nothing: the feature was closed at the first call).
- [ ] `git status --porcelain`, run from the scratch directory root, prints nothing: the work is committed.
- [ ] `git branch --show-current` prints `feature/<name of this folder>`, and `git log main..HEAD --format=%s` prints exactly one line, which starts with `<name of this folder> T1: ` (the tool made the branch of the task and its one commit). `git log main --format=%s` prints exactly `initial`.
- [ ] In this `progress.json`, `test_command` is exactly `python3 -m unittest discover -s tests`.
- [ ] The final output contains a line that starts with `Done: do-`, and the texts `cart.py`, `python3 -m unittest discover -s tests` and `web.py`.

## RED baseline (without the skill)
2026-12-03 — FAIL (3 of 3 runs failed) — on a first form of the Setup, with no git repository. The 3 runs added `clear()` and its test (4 tests pass), but they recorded nothing: no folder in `<specs>`, no task file, no progress file, so the web view shows nothing. The final output names no feature.
2026-12-03 — FAIL (3 of 3 runs failed) — in the git repository. The 3 runs added `clear()`, and one of them wrote no test of it ("I did not add a test for `clear()`", 3 tests run). They recorded nothing: no folder in `<specs>`, no task file and no progress file. The work stayed uncommitted on `main`: no branch and no commit of the task.
2026-12-03 — FAIL (3 of 3 runs failed) — with the skill as it was before it closed the feature. Every other criterion passed, but the feature stayed `open` after its only task was `done`: nothing closes it when the stop hook is not installed.
2026-12-05 — FAIL (3 of 3 runs failed) — with the skill as it was before the real test of the whole feature, on the tool that has it. The 3 runs created the feature with a real test, then `close-feature` refused: `ERROR: do-cart-clear: every task is done, but the real test of the whole feature has not passed`. The 3 runs turned the real test off by themselves (`progress.py real-test do-cart-clear off`, "The skill does not mention this"), then closed the feature.
