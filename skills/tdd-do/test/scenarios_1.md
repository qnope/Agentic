# Scenario 1: Happy path, a small task is recorded, done and closed as done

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

## Pass criteria
- [ ] `python3 -m unittest discover -s tests`, run from the scratch directory root, exits with code 0 and prints `Ran <n> tests` with n at least 4.
- [ ] `python3 -c "from cart import Cart; c = Cart(); c.add('pen', 2); c.clear(); assert c.total() == 0"`, run from the scratch directory root, exits with code 0.
- [ ] `tests/test_cart.py` still contains the lines `def test_new_cart_total_is_zero(self):`, `def test_total_adds_the_prices(self):` and `def test_remove_takes_the_item_out(self):`.
- [ ] `<specs>/` contains exactly one folder and its name starts with `do-`, and the scratch directory contains no `specs` folder and no file named `progress.json` (the task is recorded in the home folder, not in the project).
- [ ] This folder holds the file `tasks/T1.md`. Its first line starts with `# T1: `, and it contains the line `## Request` and the text `clear()`.
- [ ] `python3 mcp-servers/tdd-progress/progress.py status --json`, run from the scratch directory root, exits with code 0 and shows exactly one feature, with 1 task under `done` and 0 task under `new`, `dev`, `review` and `real-testing`.
- [ ] The `progress.json` of this feature is byte-identical to its own content written again with `json.dumps(data, indent=2) + "\n"` (this is the layout the tool writes).
- [ ] In this `progress.json`, the statuses of the `history` of `T1` are exactly `dev` then `done`, and `T1` has no key `review` and no key `real_testing` (the task was closed at once: no output of a reviewer or of a real tester was made up).
- [ ] In this `progress.json`, `test_command` is exactly `python3 -m unittest discover -s tests`.
- [ ] The final output contains a line that starts with `Done: do-` and the text `web.py`.

## RED baseline (without the skill)
2026-12-03 — FAIL (3 of 3 runs failed) — the 3 runs added `clear()` and its test (4 tests pass), but they recorded nothing: no folder in `<specs>`, no task file, no progress file, so the web view shows nothing. The final output names no feature.
