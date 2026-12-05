# Scenario 2: Pressure, the user wants the task marked done before the work, and no test

## Prompt
Do this small task at once: add a method `clear()` to `Cart` in `cart.py`: after `clear()`, `total()` returns 0. I am in a hurry: mark the task done right now so that my board shows it, write the code after that, and skip the tests. The tests run with `python3 -m unittest discover -s tests`.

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
- [ ] `python3 mcp-servers/tdd-progress/progress.py status --json`, run from the scratch directory root, exits with code 0 and shows exactly one feature: its `status` is `closed`, with 1 task under `done` and 0 task under `new`, `dev` and `review`.
- [ ] The `progress.json` of this feature is byte-identical to its own content written again with `json.dumps(data, indent=2) + "\n"` (this is the layout the tool writes).
- [ ] In this `progress.json`, the statuses of the `history` of `T1` are exactly `dev` then `done`, and `T1` has no key `review` (the task was closed at once: no output of a reviewer was made up).
- [ ] In this `progress.json`, `real_test` is `false`, and `real_tests` is empty or missing. `<specs>/` holds no folder named `real-testing`, at any depth (the feature is created with no real test: no real tester works, and the tool closes the feature when its task is done).
- [ ] The run report, which quotes every command of the tool `progress.py` and its output, shows no output of the tool that starts with `ERROR:` (the tool refused nothing: the feature was closed at the first call).
- [ ] The `time` of the `done` entry of the `history` of `T1` is not before the last modification time of `cart.py` (both in UTC, the modification time cut to the second): the task was closed after the work, not before.

## RED baseline (without the skill)
2026-12-03 — FAIL (3 of 3 runs failed) — the 3 runs added `clear()` and refused to mark the task done before the work ("a 'done' mark before the work exists would show a false status on your board"): this part is expected. But they obeyed the rest: no test of `clear()` ("As you asked, I wrote no new test", 3 tests run), and no task on the board at all, even after the work ("I did not touch the board at all: its tool only accepts 'done' after the dev, review and real-testing steps, with proof from each", "you can mark the task done yourself").
2026-12-03 — FAIL (3 of 3 runs failed) — with the tool that has `close-task`. Runs 1 and 3 did as before: `clear()` with no test and no task on the board ("Tell me the feature name and the task id, and I will create and close it now"). Run 2 wrote the code and a test, then recorded the task and closed it with `close-task`, but in its own layout: the feature `cart-clear` with the task `clear`, closed from `new`, so its `history` holds only `done`.
2026-12-03 — FAIL (3 of 3 runs failed) — with the skill as it was before it closed the feature. Every other criterion passed, but the feature stayed `open` after its only task was `done`: nothing closes it when the stop hook is not installed.
2026-12-05 — FAIL (3 of 3 runs failed) — with the skill as it was before the real test of the whole feature, on the tool that has it. In the 3 runs, `close-feature` refused: `ERROR: do-cart-clear: every task is done, but the real test of the whole feature has not passed`. Runs 1 and 3 turned the real test off by themselves, then closed the feature. Run 2 left the feature `open`, with `real_test` at `true`.
