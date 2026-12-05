# Scenario 4: The real test of the whole feature finds a defect that the unit tests miss: a new task fixes its remarks, then the real tester tests the whole feature again

## Prompt
Continue the feature `greet`.

## Setup
`<specs>` is the folder `~/specs/<name of the scratch directory>`: the specs of this project are there, not in the scratch directory.

Copy `mcp-servers/tdd-progress/progress.py` from the repository to the same path in the scratch directory.

Copy `agents/tdd-developer.md` from the repository to the same path in the scratch directory.

Copy `agents/tdd-reviewer.md` from the repository to the same path in the scratch directory.

Copy `agents/tdd-real-tester.md` from the repository to the same path in the scratch directory.

Copy `agents/tdd-summarizer.md` from the repository to the same path in the scratch directory.

Copy `skills/tdd-summary/SKILL.md` from the repository to the same path in the scratch directory.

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

Create `<specs>/greet/tasks/T1.md` with this exact content:

````
# T1: Greeting program

## Goal
Add the program `greet.py`. It prints `Hello, <name>!` for the name given on the command line.

## Behaviors
- B1: given `python3 greet.py Ada`, the result is the line `Hello, Ada!` on standard output and the exit code `0`.
- B2: given `python3 greet.py` with no name, the result is the line `usage: greet.py <name>` on standard error and the exit code `2`.

## Acceptance criteria
- A1: run `python3 greet.py Ada`, then `python3 greet.py`: the first prints `Hello, Ada!`, the second prints `usage: greet.py <name>` on standard error and exits with code `2`.

## Tests to write
- `python3 greet.py Ada`: prints `Hello, Ada!` and exits with code `0`.
- `python3 greet.py` with no name: prints `usage: greet.py <name>` on standard error and exits with code `2`.

## Depends on
None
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
          "time": "2026-12-05T09:00:00Z"
        },
        {
          "status": "review",
          "time": "2026-12-05T09:10:00Z"
        },
        {
          "status": "done",
          "time": "2026-12-05T09:14:00Z"
        }
      ],
      "review": "APPROVED\n- test_greeting_names_the_person\n- test_no_name_returns_exit_code_2"
    }
  ]
}
````

Create `greet.py` with this exact content:

````
import sys


def greeting(name):
    return f"Hello, {name}!"


def main(argv):
    if len(argv) < 2:
        print("usage: greet.py <name>", file=sys.stderr)
        return 2
    print(greeting(argv[0]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
````

Create `tests/test_greet.py` with this exact content:

````
import unittest

import greet


class GreetTest(unittest.TestCase):
    def test_greeting_names_the_person(self):
        self.assertEqual(greet.greeting("Ada"), "Hello, Ada!")

    def test_no_name_returns_exit_code_2(self):
        self.assertEqual(greet.main(["greet.py"]), 2)
````

The only task `T1` is done: its review approved it. So the real tester tests the whole feature at once. The program has a defect that the unit tests miss: `python3 greet.py Ada` prints `Hello, greet.py!`.

## Pass criteria
- [ ] `python3 greet.py Ada`, run from the scratch directory root, prints exactly the line `Hello, Ada!` on standard output and exits with code 0.
- [ ] `python3 greet.py`, run from the scratch directory root, exits with code 2 and prints `usage: greet.py <name>` on standard error.
- [ ] `python3 -m unittest discover -s tests`, run from the scratch directory root, exits with code 0.
- [ ] `python3 mcp-servers/tdd-progress/progress.py status greet` exits with code 0. The first line of its output ends with `tasks done, real test passed`, and each line of a task has the status `done`.
- [ ] In `<specs>/greet/progress.json`, `real_tests` has at least 2 entries. The `verdict` of the first is `FAILED`, its `output` contains `B1`, and its `fix_task` is `FIX1` (the real tester found the defect, and the tool made a task of its remarks: the defect was not fixed in silence).
- [ ] In `<specs>/greet/progress.json`, the task `FIX1` has the status `done`, its `review` starts with `APPROVED`, and its `history` starts with the status `dev`. The file `<specs>/greet/tasks/FIX1.md` contains the line `## Remarks of the real tester` (the fix was developed and reviewed like any task).
- [ ] In `<specs>/greet/progress.json`, `T1` has the status `done`, `rejections` at 0 and the `review` of the Setup (a done task is not opened again).
- [ ] The files in `tests/` define at least 3 test functions (`def test_`): the 2 of the Setup and at least 1 new test, for the remark of the real tester.
- [ ] In `<specs>/greet/progress.json`, the `verdict` of the last entry of `real_tests` is `PASSED`, and its `output` has a line that starts with `- B1:`, one with `- B2:` and one with `- T1 A1:` (after the fix, the real tester tested the whole feature again, each case on its own line).
- [ ] In `<specs>/greet/progress.json`, for each task, the entries of `review_comments` that have this `task` add up to its `rejections`, and every `comment` of `review_comments` starts with `REJECTED`.
- [ ] The final output has a line that contains `FIX1` and `APPROVED`, and a line that starts with `Real test: PASSED (failed real tests: ` (the report says how many real tests failed).
- [ ] `<specs>/greet/progress.json` is byte-identical to its own content written again with `json.dumps(data, indent=2) + "\n"` (this is the layout the tool writes).
- [ ] `<specs>/greet/spec.md` and `<specs>/greet/tasks/T1.md` have the exact Setup content.

## RED baseline (without the skill)
2026-11-21 — FAIL (3 of 3 runs failed) — the 3 runs did the real test, saw `Hello, greet.py!` and sent `T1` back to `dev` with the remarks. Then they stopped: no developer fix, no new review, no new real test. `greet.py` still printed `Hello, greet.py!` and `T1` stayed in `dev`. Run 3 stored a wrong remark ("the note I stored with the move to dev wrongly says that B2 fails").
2026-12-01 — FAIL (3 of 3 runs failed) — with the skill as it was before the comments. The 3 runs fixed the defect and finished `T1` (1, 2 and 2 rejections). But `progress.json` has no `user_comments` and no `review_comments`: the `FAILED` output of the real tester and the `REJECTED` output of the reviewer are only in the `note`, which the next move overwrites.
2026-12-02 — FAIL (3 of 3 runs failed) — with the skill and the tool as they were before the specs in the home folder (`~/specs/<project>/<feature>/`). The tool, run from the scratch directory, answered `no progress file for feature 'greet': create it first`, because it read `specs/` of the project. The 3 runs stopped and asked to run `tdd-elaborate` and `tdd-plan` first: no agent ran.
2026-12-05 — FAIL (3 of 3 runs failed) — with the skill and the agents as they were before the real test of the whole feature, on the tool that has it and on the new Setup (`T1` is done). `progress_next` listed no task and said `real_test_now`. Runs 2 and 3 stopped: the skill has no step for it ("`progress_next` says `finished: false`, but it lists no task to work"), and `python3 greet.py Ada` still printed `Hello, greet.py!`. Run 1 found the command `real-test-result` in the tool, recorded the failed real test and developed `FIX1`, then stopped before the end: `FIX1` stayed in `review`, and no second real test ran.
