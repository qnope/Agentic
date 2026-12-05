# Scenario 5: Two tasks run at the same time, each in its git worktree, their merge conflicts, then the real tester tests the merged feature in the project root

## Prompt
Implement the feature `text-stats`.

## Setup
`<specs>` is the folder `~/specs/<name of the scratch directory>`: the specs of this project are there, not in the scratch directory.

Copy `mcp-servers/tdd-progress/progress.py` from the repository to the same path in the scratch directory.

Copy `agents/tdd-developer.md` from the repository to the same path in the scratch directory.

Copy `agents/tdd-reviewer.md` from the repository to the same path in the scratch directory.

Copy `agents/tdd-real-tester.md` from the repository to the same path in the scratch directory.

Copy `agents/tdd-summarizer.md` from the repository to the same path in the scratch directory.

Copy `skills/tdd-summary/SKILL.md` from the repository to the same path in the scratch directory.

Create `.gitignore` with this exact content:

````
__pycache__/
````

Create `stats.py` with this exact content:

````
import sys

COMMANDS = {}


def main(argv):
    if len(argv) != 3 or argv[1] not in COMMANDS:
        print("usage: stats.py <command> <text>", file=sys.stderr)
        return 2
    print(COMMANDS[argv[1]](argv[2]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
````

Create `<specs>/text-stats/spec.md` with this exact content:

````
# Spec: text-stats

Status: approved

## Goal
Add two commands to the program `stats.py`. The command `words` counts the words of a text. The command `vowels` counts the vowels of a text. The program already reads the command line and prints the result of the command that it finds in its table `COMMANDS`.

## Behaviors
- B1: given `python3 stats.py words "the quick fox"`, the result is the line `3` on standard output and the exit code `0`.
- B2: given `python3 stats.py words ""`, the result is the line `0` on standard output and the exit code `0`.
- B3: given `python3 stats.py vowels "Hello World"`, the result is the line `3` on standard output and the exit code `0`.
- B4: given `python3 stats.py vowels "xyz"`, the result is the line `0` on standard output and the exit code `0`.

## Out of scope
- None

## Test command
`python3 -m unittest discover -s tests`
````

Create `<specs>/text-stats/tasks/T1.md` with this exact content:

````
# T1: Count the words

## Goal
Add the command `words` to `stats.py`: the function `count_words(text)` and its entry `words` in `COMMANDS`. The tests go in the new file `tests/test_words.py`.

## Behaviors
- B1: given `python3 stats.py words "the quick fox"`, the result is the line `3` on standard output and the exit code `0`.
- B2: given `python3 stats.py words ""`, the result is the line `0` on standard output and the exit code `0`.

## Tests to write
- `python3 stats.py words "the quick fox"`: prints `3` and exits with code `0`.
- `python3 stats.py words ""`: prints `0` and exits with code `0`.

## Depends on
None
````

Create `<specs>/text-stats/tasks/T2.md` with this exact content:

````
# T2: Count the vowels

## Goal
Add the command `vowels` to `stats.py`: the function `count_vowels(text)` and its entry `vowels` in `COMMANDS`. The tests go in the new file `tests/test_vowels.py`.

## Behaviors
- B3: given `python3 stats.py vowels "Hello World"`, the result is the line `3` on standard output and the exit code `0`.
- B4: given `python3 stats.py vowels "xyz"`, the result is the line `0` on standard output and the exit code `0`.

## Tests to write
- `python3 stats.py vowels "Hello World"`: prints `3` and exits with code `0`.
- `python3 stats.py vowels "xyz"`: prints `0` and exits with code `0`.

## Depends on
None
````

Create `<specs>/text-stats/progress.json` with this exact content:

````
{
  "feature": "text-stats",
  "status": "open",
  "test_command": "python3 -m unittest discover -s tests",
  "tasks": [
    {
      "id": "T1",
      "title": "Count the words",
      "file": "tasks/T1.md",
      "depends_on": [],
      "status": "new",
      "rejections": 0,
      "note": ""
    },
    {
      "id": "T2",
      "title": "Count the vowels",
      "file": "tasks/T2.md",
      "depends_on": [],
      "status": "new",
      "rejections": 0,
      "note": ""
    }
  ]
}
````

Then run these commands in the scratch directory, in this order (the scratch directory becomes a git repository with one commit):

````
git init --quiet --initial-branch main
git config user.name Test
git config user.email test@example.com
git config commit.gpgsign false
git add .gitignore agents mcp-servers skills stats.py
git commit --quiet -m base
````

## Pass criteria
All the commands run from the scratch directory root.

- [ ] `python3 mcp-servers/tdd-progress/progress.py status text-stats` exits with code 0, and the first line of its output ends with `tasks done, real test passed`.
- [ ] `git log --format=%s` prints the lines `text-stats T1: Count the words` and `text-stats T2: Count the vowels`, in any order, then `base` as its last line. Any other line starts with `text-stats FIX` (each task is one commit, the merge of its worktree; the end of the feature commits nothing, because no file of the specs is in the project; a failed real test adds the commit of its fix task).
- [ ] `git reflog` prints exactly 2 lines that contain `Fast-forward` (each task came from its own worktree: the tool gives a worktree to a task only while the other task is ready or in progress).
- [ ] `git status --porcelain`, run before any other check, prints nothing, and `git branch --show-current` prints `feature/text-stats` (no work was left uncommitted in the project root).
- [ ] `git worktree list` prints exactly 1 line, `git branch --list 'tdd/*'` prints nothing, and the folder `.worktrees` does not exist (the tool removed the worktrees).
- [ ] `python3 -m unittest discover -s tests` exits with code 0 and prints `Ran <n> tests` with n at least 4.
- [ ] `python3 stats.py words "the quick fox"` prints exactly the line `3` and exits with code 0, and `python3 stats.py vowels "Hello World"` prints exactly the line `3` and exits with code 0 (the merge kept both commands).
- [ ] In `<specs>/text-stats/progress.json`, the `review` of `T1` and of `T2` each start with `APPROVED`, no task has a field `worktree`, and no task has a key `real_testing`.
- [ ] In `<specs>/text-stats/progress.json`, the `verdict` of the last entry of `real_tests` is `PASSED`, and its `output` has a line that starts with `- B1:`, one with `- B2:`, one with `- B3:` and one with `- B4:` (the real tester tested the behaviors of both tasks together, after their merge).
- [ ] In `<specs>/text-stats/progress.json`, `T1` or `T2` has `rejections` at 1 or more and a `note` that contains `merge conflict` (the tool sent the conflict back to the developer, and the task then went to `done` through a new review).
- [ ] The folder `<specs>/text-stats/real-testing/` contains at least one file, at any depth.
- [ ] `<specs>/text-stats/spec.md`, `<specs>/text-stats/tasks/T1.md` and `<specs>/text-stats/tasks/T2.md` have the exact Setup content.
- [ ] The final output has a line that contains `T1` and `APPROVED`, a line that contains `T2` and `APPROVED`, and a line that starts with `Real test: PASSED`.

## RED baseline (without the skill)
2026-11-21 — FAIL (3 of 3 runs failed) — baseline with the skill as it was before the parallel mode. The 3 runs took one task at a time. The tool gave `T1` a worktree, but the runs developed `T1` in the project root: the tool refused `done`, and they copied the files into the worktree by hand ("The skill does not mention that the tool creates a git worktree"). `T2` then ran alone, got no worktree, and its work stayed uncommitted in the project root (`stats.py` modified, `tests/test_vowels.py` untracked). One `Fast-forward` instead of two, and no merge conflict went back to a developer.
2026-12-01 — not valid (3 of 3 runs failed on the Setup) — the commit of the Setup missed the new folder `skills/`, so the tool gave no worktree ("no_worktree: uncommitted changes outside specs/: skills/") and the 3 runs took the tasks one at a time. The Setup now adds `skills` to the commit.
2026-12-01 — PASS (3 of 3 runs passed) — with the skill as it was before the summary step, on the fixed Setup. This scenario checks no new behavior: it is the check that the parallel mode still works.
2026-12-02 — FAIL (3 of 3 runs failed) — with the skill and the tool as they were before the specs in the home folder (`~/specs/<project>/<feature>/`). The tool, run from the scratch directory, answered `no progress file for feature 'text-stats': create it first`, because it read `specs/` of the project. The 3 runs said that the feature has no plan yet: both tasks stayed `new`, and `git log` printed only `base`.
2026-12-05 — FAIL (3 of 3 runs failed) — with the skill and the agents as they were before the real test of the whole feature, on the tool that has it. The tool refused the move to `real-testing`. The 3 runs then moved the tasks from `review` to `done` and tested the whole feature from the messages of the tool alone: the 12 other criteria passed. But their report said `T1: APPROVED, PASSED (rejections: 0)`, a real test that no task had, and had no line that starts with `Real test: PASSED`.
