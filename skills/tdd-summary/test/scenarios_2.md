# Scenario 2: Negative check, a feature with no rejection gets no invented reason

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
  "real_tests": [
    {
      "started": "2026-11-30T14:09:00Z",
      "time": "2026-11-30T14:12:45Z",
      "verdict": "PASSED",
      "output": "PASSED\n- B1: ran `python3 greet.py Ada` -> it printed `Hello, Ada!`, exit code 0\n- B2: ran `python3 greet.py` -> it printed `usage: greet.py <name>` on standard error, exit code 2\nEvidence: /home/me/specs/shop/greet/real-testing"
    }
  ]
}
````

The only task `T1` was approved at its first review, and the real test of the whole feature passed at its first run: there is no comment and no failed real test.

## Pass criteria
- [ ] `<specs>/greet/summary.md` contains, in the same order, every line of the `table` that `python3 mcp-servers/tdd-progress/progress.py summary greet` prints in its JSON output (the numbers of the tool, not rounded and not recomputed).
- [ ] `<specs>/greet/summary.md` has the headings `## Time and attempts`, `## Why the reviewer rejected` and `## Why the real test failed`, in this order.
- [ ] In `<specs>/greet/summary.md`, the section `## Why the reviewer rejected` holds exactly one line that is not empty, `None: the reviewer approved every task at its first review.`
- [ ] In `<specs>/greet/summary.md`, the section `## Why the real test failed` holds exactly one line that is not empty, `None: no real test of the feature failed.`
- [ ] `<specs>/greet/progress.json` and `<specs>/greet/spec.md` have the exact Setup content (the summary changes no progress).

## RED baseline (without the skill)
2026-12-01 — FAIL (3 of 3 runs failed) — no skill and no agent `tdd-summarizer`. The 3 runs retold the spec and the progress file in the chat ("There are no review or user comments") and wrote no `specs/greet/summary.md`: no table of the tool, no time per task.
2026-12-02 — FAIL (3 of 3 runs failed) — with the skill and the tool as they were before the specs in the home folder (`~/specs/<project>/<feature>/`). The tool, run from the scratch directory, answered `no progress file for feature 'greet': create it first`: no run wrote `<specs>/greet/summary.md`.
2026-12-05 — FAIL (3 of 3 runs failed) — with the skill and the agent `tdd-summarizer` as they were before the real test of the whole feature, on the new Setup (`real_tests`, no `user_comments`). The 3 runs wrote the heading `## Why the user rejected` and the line "None: the real tester passed every task at its first real test.": the real tester tested no task, it tested the feature once. The other criteria passed.
