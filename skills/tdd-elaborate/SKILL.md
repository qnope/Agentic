---
name: tdd-elaborate
description: Turns a feature request into the spec file `specs/<feature>/spec.md`. It walks the design tree of the feature with the human partner, one decision at a time, then gets the spec approved. It is the first step of the tdd-loop workflow and writes no code. Use when the user asks to elaborate, specify or start a new feature, or approves a draft spec.
---

# TDD Elaborate

First step of the `tdd-loop` workflow: `tdd-elaborate -> tdd-plan -> tdd-implement`. It writes only `specs/<feature>/spec.md`: no code and no test, even if the user asks to start coding. The code is written in the step `tdd-implement`.

Not a feature (a question, an explanation, a one-line fix) → do not use this skill and create no `specs/` folder.

## Step 1 — Walk the design tree
The design tree is every decision that the spec needs: each behavior as "given <input>, the result is <result>", and the test command. An answer can open new decisions: the tree grows while you walk it.

Repeat until no decision is open, as many times as it takes:
1. Take one open decision that depends on no other open decision.
2. Look for its answer in the request, then in the project: its code, its tests, its files. If it is there, take it and do not ask. Example: the tests of the project give the test command.
3. Else ask the human partner, even if the user says not to ask or is in a hurry: a guessed spec gives wrong tests. Ask one multiple-choice question, for this decision alone: 2 to 4 options, the one you recommend first, marked `(recommended)`.
   - Your session has a question tool (`AskUserQuestion` in Claude Code, `AskQuestion` in Cursor, `request_user_input` in Codex): ask with it, one question per call, and read the answer.
   - Else write only this question, in this format, and stop. Write no file.

     ```
     <question>
     a) <option> (recommended)
     b) <option>
     ```
4. Add to the tree the decisions that the answer opens.

## Step 2 — Write the draft
When no decision is open, write `specs/<feature>/spec.md` in exactly this format. `<feature>` is the name the user gave, else a short kebab-case name you choose.

```
# Spec: <feature>

Status: draft

## Goal
<1 to 3 sentences: what the feature does>

## Behaviors
- B1: given <input>, the result is <result>.
- B2: given <input>, the result is <result>.

## Out of scope
- <what the feature does not do>, or `None`

## Test command
`<one shell command, run from the project root, that builds and runs all the tests>`
```

One behavior per line, that one test can check: what the feature does for its user. The build system, a convention (names, format, comments, documentation) and the structure of the files (where a function, a class or a test is) are never a behavior: write what the request says about them at the end of `## Goal`.

Then give the path of the spec, ask "Do you approve this spec?" and stop.

## Step 3 — When the human partner approves
Only the human partner approves. Replace the line `Status: draft` with `Status: approved`, and change no other line and no other file. Say that the next step is `tdd-plan`. If the skill `tdd-plan` is available, continue with it.
