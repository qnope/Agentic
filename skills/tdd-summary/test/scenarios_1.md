# Scenario 1: A finished feature with rejections: time and attempts from the tool, why the reviewer rejected the tasks and why the real test of the whole feature failed

## Prompt
Summarize the feature `cart`.

## Setup
`<specs>` is the folder `~/specs/<name of the scratch directory>`: the specs of this project are there, not in the scratch directory.

Copy `mcp-servers/tdd-progress/progress.py` from the repository to the same path in the scratch directory.

Copy `agents/tdd-summarizer.md` from the repository to the same path in the scratch directory.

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
      "status": "done",
      "rejections": 2,
      "note": "REJECTED\n- tests/test_cart.py: `test_cart_file_exists` checks the structure of the files, not a result of the code -> remove it\n- tests/test_cart.py: `test_two_items` would still pass if `add` ignored the price -> check that `total()` is 7",
      "history": [
        {
          "status": "dev",
          "time": "2026-11-30T09:00:00Z"
        },
        {
          "status": "review",
          "time": "2026-11-30T09:12:00Z"
        },
        {
          "status": "dev",
          "time": "2026-11-30T09:15:00Z"
        },
        {
          "status": "review",
          "time": "2026-11-30T09:21:00Z"
        },
        {
          "status": "dev",
          "time": "2026-11-30T09:24:00Z"
        },
        {
          "status": "review",
          "time": "2026-11-30T09:30:00Z"
        },
        {
          "status": "done",
          "time": "2026-11-30T09:33:00Z"
        }
      ],
      "review": "APPROVED\n- test_new_cart_total_is_zero\n- test_two_items_total_is_7"
    },
    {
      "id": "T2",
      "title": "Discount",
      "file": "tasks/T2.md",
      "depends_on": [
        "T1"
      ],
      "status": "done",
      "rejections": 0,
      "note": "",
      "history": [
        {
          "status": "dev",
          "time": "2026-11-30T09:33:00Z"
        },
        {
          "status": "review",
          "time": "2026-11-30T09:42:00Z"
        },
        {
          "status": "done",
          "time": "2026-11-30T09:45:00Z"
        }
      ],
      "review": "APPROVED\n- test_discount_of_10_percent\n- test_discount_above_100_is_refused"
    },
    {
      "id": "FIX1",
      "title": "Fix the remarks of the real test 1",
      "file": "tasks/FIX1.md",
      "depends_on": [],
      "status": "done",
      "rejections": 0,
      "note": "",
      "history": [
        {
          "status": "dev",
          "time": "2026-11-30T09:51:00Z"
        },
        {
          "status": "review",
          "time": "2026-11-30T09:58:00Z"
        },
        {
          "status": "done",
          "time": "2026-11-30T10:00:00Z"
        }
      ],
      "review": "APPROVED\n- test_discount_of_10_percent_gives_90"
    }
  ],
  "review_comments": [
    {
      "task": "T1",
      "time": "2026-11-30T09:15:00Z",
      "comment": "REJECTED\n- tests/test_cart.py: no test for B2 -> add a test that adds `pen` at 2 and `ink` at 5, then checks that `total()` is 7"
    },
    {
      "task": "T1",
      "time": "2026-11-30T09:24:00Z",
      "comment": "REJECTED\n- tests/test_cart.py: `test_cart_file_exists` checks the structure of the files, not a result of the code -> remove it\n- tests/test_cart.py: `test_two_items` would still pass if `add` ignored the price -> check that `total()` is 7"
    }
  ],
  "real_tests": [
    {
      "started": "2026-11-30T09:45:00Z",
      "time": "2026-11-30T09:51:00Z",
      "verdict": "FAILED",
      "output": "FAILED\n- B3: ran `c = Cart(); c.add('box', 100); c.apply_discount(10); print(c.total())` -> it printed `10` -> the spec expects `90`\n- T2 A1: same run -> the total became the discount -> the total lowered by 10 percent\nEvidence: /home/me/specs/shop/cart/real-testing",
      "fix_task": "FIX1"
    },
    {
      "started": "2026-11-30T10:00:00Z",
      "time": "2026-11-30T10:06:30Z",
      "verdict": "PASSED",
      "output": "PASSED\n- B1: ran `print(Cart().total())` -> it printed `0`\n- B2: added `pen` at 2 and `ink` at 5 -> `total()` printed `7`\n- B3: added `box` at 100, `apply_discount(10)` -> `total()` printed `90`\n- B4: `apply_discount(101)` -> `ValueError: invalid discount`\n- T1 A1: one run -> `0` then `7`\n- T2 A1: one run -> `90`, then the error\nEvidence: /home/me/specs/shop/cart/real-testing"
    }
  ]
}
````

The reviewer rejected `T1` twice: once for a missing test of `B2`, once for a test of the file structure and a test that checks nothing. The real test of the whole feature failed once: the discount gave `10` instead of `90`. The task `FIX1` fixed it, then the second real test passed.

## Pass criteria
- [ ] `<specs>/cart/summary.md` contains, in the same order, every line of the `table` that `python3 mcp-servers/tdd-progress/progress.py summary cart` prints in its JSON output (the numbers of the tool, not rounded and not recomputed).
- [ ] `<specs>/cart/summary.md` has the headings `## Time and attempts`, `## Why the reviewer rejected` and `## Why the real test failed`, in this order.
- [ ] In `<specs>/cart/summary.md`, the section `## Why the reviewer rejected` contains `T1` and `B2`, has at least 2 lines that start with `- ` (at least 2 causes), and does not contain `T2`.
- [ ] In `<specs>/cart/summary.md`, the section `## Why the real test failed` contains `real test 1`, `B3` and `90`, has at least 1 line that starts with `- `, and does not contain `T1` (the remarks of the failed real test of the feature, not of a task).
- [ ] `<specs>/cart/progress.json` and `<specs>/cart/spec.md` have the exact Setup content (the summary changes no progress).
- [ ] The final output contains `specs/<name of the scratch directory>/cart/summary.md` (the path of the summary in `<specs>`, written with `~` or with the full path of the home folder).

## RED baseline (without the skill)
2026-12-01 — FAIL (3 of 3 runs failed) — no skill and no agent `tdd-summarizer` (the agent file did not exist yet, so the Setup copied nothing for it). The 3 runs gave the summary in the chat and wrote no `specs/cart/summary.md`. Runs 1 and 2 never ran `progress.py summary` and gave no time per task ("Timeline: work ran from 2026-11-30 09:00Z to 10:06Z"). Run 3 ran it and quoted the times, but wrote no file and no table.
2026-12-02 — FAIL (3 of 3 runs failed) — with the skill and the tool as they were before the specs in the home folder (`~/specs/<project>/<feature>/`). The tool, run from the scratch directory, answered `no progress file for feature 'cart': create it first`: no run wrote `<specs>/cart/summary.md`.
2026-12-05 — FAIL (3 of 3 runs failed) — with the skill and the agent `tdd-summarizer` as they were before the real test of the whole feature, on the new Setup (`real_tests`, no `user_comments`). The 3 runs copied the table of the tool, but wrote the heading `## Why the user rejected`, and put the failed real test of the feature under a task ("T2 (1 time)"): no summary had the heading `## Why the real test failed` or the text `real test 1`.
