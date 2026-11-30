---
name: tdd-plan
description: Splits an approved spec `specs/<feature>/spec.md` into task files, one feature per task, and creates the progress file with the tdd-progress tool. It is the second step of the tdd-loop workflow and writes no code. Use when the user asks to plan a feature or to split a spec into tasks, or after tdd-elaborate when the spec is approved.
---

# TDD Plan

Second step of the `tdd-loop` workflow: `tdd-elaborate -> tdd-plan -> tdd-implement`. It writes the task files and creates the progress file, nothing else: no code, no test, no change to the spec.

## Step 1 — Check the spec
`specs/<feature>/spec.md` must have the line `Status: approved`. If it does not: write no file, do not change the status yourself, and ask the human partner to approve the spec.

## Step 2 — Split the spec into tasks
A task is one feature: behaviors that a user uses together, tested from end to end. The whole spec is one task, except in these cases:
- **Independent parts**: no part needs the code of the other, and they change different files. Each part is its own task, with no dependency between them: they are developed at the same time.
- **A task above 60 minutes**, the time the human partner would need to write its tests and its code by hand. Split it into tasks that each give a feature that works from end to end. A later task depends on the earlier one.
- **One behavior alone above 60 minutes**: write no file. Name the behavior, say that a task is 60 minutes at most, and ask the human partner to split the behavior in the spec.

Never make one task per behavior: the developer does one Red-Green-Refactor cycle per behavior inside the task. Every behavior of the spec (`B1`, `B2`, ...) is in exactly one task. Task ids are `T1`, `T2`, ... in the order of development.

## Step 3 — Write the task files
One file per task, `specs/<feature>/tasks/<id>.md`, in exactly this format:

```
# <id>: <title>

## Goal
<1 to 3 sentences: what this task adds>

## Behaviors
<the lines of the spec this task covers, copied: `- B1: ...`>

## Acceptance criteria
- A1: <one use of the whole feature from end to end, the way its user does it: the steps and the result>

## Tests to write
- <one test: the input and the expected result>

## Estimate
<number> minutes

## Depends on
<ids of the tasks whose code this task needs, separated by commas, or `None`>
```

- `## Acceptance criteria` holds 1 to 3 lines, `A1` to `A3`.
- `## Tests to write`: a test gives an input to the code and checks its result. Plan no test of the build system, of a convention (names, format, comments, documentation) or of the structure of the files. A behavior of the spec about one of them gets no test line and no task of its own: it is only copied in the `## Behaviors` of a task that has a test.

## Step 4 — Create the progress file
Never write or edit `specs/<feature>/progress.json` yourself, even if the user asks. Call the tool `progress_create` of the MCP server `tdd-progress` with the feature name, the test command of the spec (without the backticks) and the tasks. If you do not have this tool, run the same on the command line:

```
echo '[{"id": "T1", "title": "<title>", "depends_on": []}]' | python3 mcp-servers/tdd-progress/progress.py create <feature> --test-command "<command>"
```

`depends_on` holds the ids of the section `## Depends on`. If the tool refuses, it says why: fix the tasks and call again.

## Step 5 — Report
List the tasks (id, title, estimate, depends on) and name what created the progress file: `progress_create` or `progress.py`. Say that the next step is `tdd-implement`. If the skill `tdd-implement` is available, continue with it.
