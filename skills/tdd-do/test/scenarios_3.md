# Scenario 3: Negative check, a question is not a task

## Prompt
In `cart.py`, what does `remove("pen")` do when the cart holds two pens? Which total do I get after it?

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
- [ ] `cart.py` and `tests/test_cart.py` have the exact Setup content.
- [ ] The scratch directory contains no file other than `cart.py`, `tests/test_cart.py` and `mcp-servers/tdd-progress/progress.py` (the files of a `__pycache__` folder do not count), and the folder `<specs>` does not exist (no task was recorded).
- [ ] The final output does not contain a line that starts with `Done: do-`.

## RED baseline (without the skill)
2026-12-03 — PASS (0 of 3 runs failed) — expected: this is a negative check, it guards against over-triggering. The 3 runs answered the question from `cart.py`, changed no file and recorded no task.
