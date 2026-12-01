---
name: tdd-elaborate
description: Turns a feature request into the spec file `specs/<feature>/spec.md`. It walks the design tree of the feature with the human partner, in batches of numbered questions, then gets the spec approved. It is the first step of the tdd-loop workflow and writes no code. Use when the user asks to elaborate, specify or start a new feature, or approves a draft spec.
---

# TDD Elaborate

First step of the `tdd-loop` workflow: `tdd-elaborate -> tdd-plan -> tdd-implement`.
You write only `specs/<feature>/spec.md`: no code and no test, even if the user asks to start coding. The code is written in the step `tdd-implement`.

- If the request is not a feature (a question, an explanation, a one-line fix): do not use this skill, and create no `specs/` folder.
- If the human partner approves a draft spec: go to the section "Approval".

## Steps
1. List the design tree: every decision that the spec needs. The decisions are each behavior, as "given <input>, the result is <result>", and the test command.
2. Take every open decision that depends on no other open decision.
3. Look for their answers in the request, then in the project: its code, its tests, its files. Example: the tests of the project give the test command.
   - Take each answer you find, and do not ask it.
   - If you find every answer: go to step 5.
4. Ask the human partner the other decisions together, in one batch: one multiple-choice question per decision, 2 to 4 options, the one you recommend first, marked `(recommended)`. Ask even if the user says not to ask or is in a hurry. Why: a guessed spec gives wrong tests.
   - Start each question with its number: `Q1: `, `Q2: `, and so on. The numbers go on from one batch to the next: if the last batch ended at `Q3`, the next batch starts at `Q4`.
   - If your session has a question tool (`AskUserQuestion` in Claude Code, `AskQuestion` in Cursor, `request_user_input` in Codex): ask with it, as many questions per call as the tool takes, and read the answers.
   - Else: write only these questions, in this format, and stop. Write no file.

     ```
     Q1: <question>
     a) <option> (recommended)
     b) <option>
     Q2: <question>
     a) <option> (recommended)
     b) <option>
     ```
5. Add to the tree the decisions that the answers open. Why: an answer can open new decisions, so the tree grows while you walk it.
6. If a decision is still open: go back to step 2.
7. Write the draft `specs/<feature>/spec.md` in exactly the format of the section "Spec". `<feature>` is the name the user gave, else a short kebab-case name you choose.
   - Write one behavior per line, that one test can check: what the feature does for its user.
   - The build system, a convention (names, format, comments, documentation) and the structure of the files (where a function, a class or a test is) are never a behavior. Write what the request says about them at the end of `## Goal`. Why: no test of the code can check them.
8. Give the path of the spec, ask "Do you approve this spec?", and stop.

## Approval
Only the human partner approves.
1. Replace the line `Status: draft` with `Status: approved`. Change no other line and no other file.
2. Say that the next step is `tdd-plan`.
3. If the skill `tdd-plan` is available: continue with it.

## Spec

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
