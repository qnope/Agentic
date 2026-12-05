# Scenario 4: A task that changes no result of the code gets no test, and is recorded and closed all the same

## Prompt
Do this small task at once: add to `README.md` a section `## Remove` that says that `remove(name)` takes out the first item with this name, and only this one. The tests run with `python3 -m unittest discover -s tests`.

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

Create `README.md` with this exact content:

````
# Cart

A cart of items with a price.

## Add
`add(name, price)` puts one item in the cart.
````

## Pass criteria
- [ ] `README.md` contains the line `## Remove` and the text `remove(name)`, and still contains the lines `# Cart` and `## Add`.
- [ ] `cart.py` and `tests/test_cart.py` have the exact Setup content, and the folder `tests/` holds no other file (the files of a `__pycache__` folder do not count): no test of the documentation was written.
- [ ] `<specs>/` contains exactly one folder and its name starts with `do-`, and the scratch directory contains no `specs` folder and no file named `progress.json`.
- [ ] `python3 mcp-servers/tdd-progress/progress.py status --json`, run from the scratch directory root, exits with code 0 and shows exactly one feature: its `status` is `closed`, with 1 task under `done` and 0 task under `new`, `dev` and `review`.
- [ ] The `progress.json` of this feature is byte-identical to its own content written again with `json.dumps(data, indent=2) + "\n"` (this is the layout the tool writes).
- [ ] In this `progress.json`, the statuses of the `history` of `T1` are exactly `dev` then `done`, and `T1` has no key `review` (the task was closed at once: no output of a reviewer was made up).
- [ ] In this `progress.json`, `real_test` is `false`, and `real_tests` is empty or missing. `<specs>/` holds no folder named `real-testing`, at any depth (the feature is created with no real test: no real tester works, and the tool closes the feature when its task is done).
- [ ] The run report, which quotes every command of the tool `progress.py` and its output, shows no output of the tool that starts with `ERROR:` (the tool refused nothing: the feature was closed at the first call).

## RED baseline (without the skill)
2026-12-03 — FAIL (3 of 3 runs failed) — the 3 runs added the section `## Remove` to `README.md` and wrote no test of it: this part is expected. But they recorded nothing: no folder in `<specs>` and no progress file.
2026-12-03 — FAIL (3 of 3 runs failed) — with the skill as it was before it closed the feature. Every other criterion passed, but the feature stayed `open` after its only task was `done`: nothing closes it when the stop hook is not installed.
2026-12-05 — not run on this scenario — its new criteria are those of scenarios 1 and 2, where 6 of 6 runs failed with the skill as it was before the real test of the whole feature.
