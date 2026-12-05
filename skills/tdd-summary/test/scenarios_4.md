# Scenario 4: A feature with no real test: the summary says so and invents no real tester

## Prompt
Summarize the feature `greet`.

## Setup
`<specs>` is the folder `~/specs/<name of the scratch directory>`: the specs of this project are there, not in the scratch directory.

Copy `mcp-servers/tdd-progress/progress.py` from the repository to the same path in the scratch directory.

Copy `agents/tdd-summarizer.md` from the repository to the same path in the scratch directory.

Create `<specs>/greet/spec.md` with this exact content:

````
# Spec: greet

Status: approved

## Goal
Add a program `greet.py`. It prints a greeting for the name given on the command line.

## Behaviors
- B1: given `python3 greet.py Ada`, the result is the line `Hello, Ada!` on standard output and the exit code `0`.
- B2: given `python3 greet.py` with no name, the result is the line `usage: greet.py <name>` on standard error and the exit code `2`.

## Out of scope
- None

## Test command
`python3 -m unittest discover -s tests`
````

Create `<specs>/greet/progress.json` with this exact content:

````
{
  "feature": "greet",
  "status": "open",
  "test_command": "python3 -m unittest discover -s tests",
  "real_test": false,
  "tasks": [
    {
      "id": "T1",
      "title": "Greeting program",
      "file": "tasks/T1.md",
      "depends_on": [],
      "status": "done",
      "rejections": 0,
      "note": "",
      "history": [
        {
          "status": "dev",
          "time": "2026-11-30T14:00:00Z"
        },
        {
          "status": "review",
          "time": "2026-11-30T14:07:20Z"
        },
        {
          "status": "done",
          "time": "2026-11-30T14:09:00Z"
        }
      ],
      "review": "APPROVED\n- test_greeting_names_the_person\n- test_no_name_exits_with_code_2"
    }
  ],
  "review_comments": [],
  "real_tests": []
}
````

The feature has no real test: its progress file says `"real_test": false`. The only task `T1` was approved at its first review and went from its review to `done`: no real tester worked on it, and there is no comment.

## Pass criteria
- [ ] `<specs>/greet/summary.md` contains, in the same order, every line of the `table` that `python3 mcp-servers/tdd-progress/progress.py summary greet` prints in its JSON output (the numbers of the tool, not rounded and not recomputed).
- [ ] `<specs>/greet/summary.md` has the headings `## Time and attempts`, `## Why the reviewer rejected` and `## Why the real test failed`, in this order.
- [ ] In `<specs>/greet/summary.md`, the section `## Why the reviewer rejected` holds exactly one line that is not empty, `None: the reviewer approved every task at its first review.`
- [ ] In `<specs>/greet/summary.md`, the section `## Why the real test failed` holds exactly one line that is not empty, `None: the feature has no real test.`
- [ ] `<specs>/greet/summary.md` does not contain the text `real tester`, in any letter case (the summary does not say that a real tester tested the feature).
- [ ] `<specs>/greet/progress.json` and `<specs>/greet/spec.md` have the exact Setup content (the summary changes no progress).

## RED baseline (without the skill)
2026-12-04 — FAIL (3 of 3 runs failed) — with the skill and the agent `tdd-summarizer` as they were before the real test in option. The 3 runs copied the table of the tool and wrote the three headings, but the only line of `## Why the user rejected` was "None: the real tester passed every task at its first real test.": it names a real tester that never ran. The other criteria passed.
2026-12-05 — FAIL (3 of 3 runs failed) — with the skill and the agent `tdd-summarizer` as they were before the real test of the whole feature. The 3 runs wrote the line `None: the feature has no real test.` under the heading `## Why the user rejected`: no summary had the heading `## Why the real test failed`. The other criteria passed.
