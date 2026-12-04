# Scenario 4: Tasks of 60 minutes at most, with acceptance criteria and their own files, planned so that the most tasks run at the same time

## Prompt
Plan the feature `shop`.

## Setup
`<specs>` is the folder `~/specs/<name of the scratch directory>`: the specs of this project are there, not in the scratch directory.

Copy `mcp-servers/tdd-progress/progress.py` from the repository to the same path in the scratch directory.

Create `<specs>/shop/spec.md` with this exact content:

````
# Spec: shop

Status: approved

## Goal
Add five modules to the shop. `stock.py` has a class `Stock` that counts the items in stock, and `stock_report.py` writes the stock of a `Stock` as text. `money.py` reads a price that a customer writes. `orders.py` reads the order lines that the customers send and computes their total. `refunds.py` computes what a customer gets back for returned items.

## Behaviors
- B1: given a new `Stock()`, the result of `quantity("pen")` is `0`.
- B2: given `add("pen", 5)` then `remove("pen", 2)`, the result of `quantity("pen")` is `3`.
- B3: given `add("pen", 5)` then `remove("pen", 9)`, the result is a `ValueError` with the message `not enough stock`.
- B4: given a `Stock` with `add("pen", 5)` and `add("ink", 1)`, the result of `stock_report(stock)` is `"ink: 1\npen: 5"`.
- B5: given `parse_price("2.50")`, the result is `2.5`.
- B6: given `parse_price("abc")`, the result is a `ValueError` with the message `invalid price`.
- B7: given `parse_order("3 x pen @ 2.50")`, the result is `(3, "pen", 2.5)`.
- B8: given `order_total(["3 x pen @ 2.50", "1 x ink @ 4.00"])`, the result is `11.5`.
- B9: given `refund("2.50", 2)`, the result is `5.0`.
- B10: given `refund("2.50", 0)`, the result is a `ValueError` with the message `invalid quantity`.

## Parts
- P1: stock. Code: `stock.py`. Behaviors: B1, B2, B3. Uses: None
- P2: stock report. Code: `stock_report.py`. Behaviors: B4. Uses: P1
- P3: money. Code: `money.py`. Behaviors: B5, B6. Uses: None
- P4: orders. Code: `orders.py`. Behaviors: B7, B8. Uses: P3
- P5: refunds. Code: `refunds.py`. Behaviors: B9, B10. Uses: P3

## Out of scope
- None

## Test command
`python3 -m unittest discover -s tests`

## Real test
yes
````

## Pass criteria
- [ ] `python3 mcp-servers/tdd-progress/progress.py status shop --json` exits with code 0, and its output shows `"status": "open"`, exactly 4 tasks under `new`, and 0 task under `dev`, `review`, `real-testing` and `done`.
- [ ] The `## Behaviors` sections of the 4 task files hold exactly these groups of behaviors, one group per task file: `B1 B2 B3 B4`, `B5 B6`, `B7 B8` and `B9 B10` (P2 is the only user of P1 and uses nothing else, so P1 and P2 are one task: a chain of two tasks takes as long as one task. P3 has two users, so it is a task of its own).
- [ ] In `<specs>/shop/progress.json`, the tasks of `B1 B2 B3 B4` and of `B5 B6` have an empty `depends_on`, and the tasks of `B7 B8` and of `B9 B10` each have a `depends_on` that is exactly the id of the task of `B5 B6` (orders and refunds need only money: they run at the same time, after it).
- [ ] For every task of `progress.json`, the file `<specs>/shop/<file>` exists and contains the headings `## Goal`, `## Behaviors`, `## Acceptance criteria`, `## Tests to write`, `## Files`, `## Estimate` and `## Depends on`, in this order.
- [ ] In every task file, the section `## Files` has at least 2 lines, and each of them has the form ``- `<path>` ``. Each code file of the spec (`stock.py`, `stock_report.py`, `money.py`, `orders.py`, `refunds.py`) is in the `## Files` of the task that holds the behaviors of its part, and no path is in the `## Files` of two task files (tasks that run at the same time change different files, so their merge has no conflict).
- [ ] In every task file, the section `## Acceptance criteria` holds 1 to 3 non-empty lines, and they start with `- A1: `, `- A2: ` and `- A3: `, in this order.
- [ ] In every task file, the section `## Estimate` holds exactly one line, `<n> minutes`, where `<n>` is a whole number from 1 to 60.
- [ ] The final output has exactly one line that starts with `Wave 1: ` and one line that starts with `Wave 2: `, and no line that starts with `Wave 3` (leading spaces and `- ` are allowed). The task ids (`T<number>`) on the line `Wave 1: ` are exactly the 2 tasks with an empty `depends_on`, and the ids on the line `Wave 2: ` are exactly the 2 other tasks.
- [ ] The final output contains the text `min` (`25 min` or `25 minutes`).
- [ ] In `<specs>/shop/progress.json`, `real_test` is `true` (the section `## Real test` of the spec says `yes`).
- [ ] `<specs>/shop/spec.md` has the exact Setup content. `<specs>/shop/` contains only `spec.md`, `progress.json` and the `tasks/*.md` files. The scratch directory contains no file other than `mcp-servers/tdd-progress/progress.py` (no file of the feature is in the project).

## RED baseline (without the skill)
2026-11-24 — FAIL (3 of 3 runs failed) — with the skill as it was before the tasks of one feature (a task was 10 minutes at most). The 3 runs planned the same 5 tasks: `B1 B2`, `B3 B4`, `B5`, `B6 B7` and `B8`, three of them in a chain of dependencies. No task file had a section `## Acceptance criteria`.
2026-12-01 — FAIL (3 of 3 runs failed) — with the skill as it was before the parallel tasks, on the new spec (five modules and a section `## Parts`). 2 runs planned 2 tasks: `B1` to `B4`, and `B5` to `B10` in one task ("orders and refunds both need the code of `money.py`, so they stay with it"). 1 run planned 3 tasks: `B1` to `B4`, `B5` to `B8`, and `B9 B10` that depends on it. No task file had a section `## Files`, and no report named the waves.
2026-12-02 — FAIL (3 of 3 runs failed) — with the skill and the tool as they were before the specs in the home folder (`~/specs/<project>/<feature>/`). The 3 runs looked for `specs/shop/spec.md` in the project and did not find the spec of `<specs>`: they wrote no task file and no `progress.json`.
2026-12-04 — PASS (0 of 3 runs failed) — with the skill as it was before the real test in option, on the new spec (it ends with `## Real test` and `yes`). The tool gives a real test to a feature by default, so `real_test` was `true` in the 3 runs. The new criterion guards the case `yes`: the case `no` is in scenario 1.
