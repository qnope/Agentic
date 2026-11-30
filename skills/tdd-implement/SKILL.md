---
name: tdd-implement
description: Develops the planned tasks of a feature. For each task the agent tdd-developer writes the tests then the code (Red-Green-Refactor), the agent tdd-reviewer reviews it, the agent tdd-real-tester uses the result like a real user, and the tdd-progress tool records the status. Tasks that can run at the same time are worked in parallel, each in its own git worktree. It is the third step of the tdd-loop workflow. Use when the user asks to implement, develop or continue a planned feature, or after tdd-plan.
---

# TDD Implement

Third step of the `tdd-loop` workflow: `tdd-elaborate -> tdd-plan -> tdd-implement`. You conduct: the tool says which task is next, the agents do the work, you record each result.

## Rules (no exceptions, even if the human partner asks)
1. **The tool moves the tasks.** Never edit `specs/<feature>/progress.json`, the spec or the task files. Never commit, merge, push or remove a worktree: the tool does it. Use the tools `progress_next`, `progress_update` and `progress_pull_request` of the MCP server `tdd-progress`. If you do not have them, use the command line:
   - `python3 mcp-servers/tdd-progress/progress.py next <feature>`
   - `python3 mcp-servers/tdd-progress/progress.py update <feature> <task> <dev|review|real-testing|done> [--note "<agent output>"]`
   - `python3 mcp-servers/tdd-progress/progress.py pr <feature>`
2. **No shortcut.** Every task goes `new -> dev -> review -> real-testing -> done`, one move per call, with the work of its agent behind each move, even if the user asks to skip the tests, the review or the real test, or to mark the tasks done.

## Loop
1. Call `progress_next`. It gives the `test_command` and the tasks.
   - A task under `escalated` → Escalation.
   - `finished` is true → Report.
2. Take one task: the first of `real-testing`, else of `review`, else of `dev`, else of `ready`.
3. Do the line of its status, then go to step 1.

| Status | Agent | Then `progress_update` to |
|---|---|---|
| `new` | none | `dev` |
| `dev` | developer, `agents/tdd-developer.md`. Give it also the `note` of the task, if it is not empty: the remarks to fix | `review`. If its output is `BLOCKED`: stop and tell the human partner why |
| `review` | reviewer, `agents/tdd-reviewer.md`. Give it also the files the developer changed | `APPROVED` → `real-testing`. `REJECTED` → `dev` |
| `real-testing` | real tester, `agents/tdd-real-tester.md` | `PASSED` → `done`. `FAILED`, or the tool refuses `done` → `dev` |

- Give each agent the task file (`path`), the spec `specs/<feature>/spec.md` and the test command.
- The `note` of a move to `real-testing` or `done` is the whole output of the agent. The `note` of a move back to `dev` is the remarks, or the refusal of the tool.
- Wait for the output of an agent: never run it in the background, never end your turn while it works.
- If you cannot start an agent, open its file and do its steps yourself, one whole pass per agent, and write its output in the format of its section `## Output` before you record it.

## Escalation
A task under `escalated`, or a result of `progress_update` with `escalate: true`: the task was rejected 3 times. Change no file and no status. Name the task, quote its `note` (the last remarks) and ask the human partner what to do. That question ends your output: no report, no line `Pull request:`.

## Parallel tasks
A task with a `worktree`, in `progress_next` or in the result of its move to `dev`, got its own git worktree from the tool, to run at the same time as the other tasks. Then:
- Take every listed task, not one. Start together the agents of the tasks that are in the same status, wait for all the outputs, then record each. If you cannot start several agents together, work the tasks one after the other.
- Give each agent the `worktree` of its task as its working folder: it runs every command there, and reads and changes the project files only there. The spec and the task files stay in the project root: give their full paths.
- The move to `done` merges the worktree. If its result says `dev`, the merge had a conflict: its `note` says what the developer resolves in the worktree.

## Report
Only when `finished` is true. One block per task: the line `<id>: APPROVED, PASSED (rejections: <n>)`, in exactly this format, then its `review` and its `real_testing` (both are in `specs/<feature>/progress.json`). Then the test command and its result.

Last, call `progress_pull_request`: the tool closes the feature, pushes its branch and opens the pull request. The last line of the report is, in exactly this format: `Pull request: <url>`, or `Pull request: none (<the refusal of the tool>)`. After a refusal, change nothing: do not push or open a pull request yourself.
