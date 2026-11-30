# Scenario 2: The command line of a tool becomes the transcript of a terminal session, with no code

## Prompt
Prototype the command line of the tool of this project: the commands `todo add <text>`, `todo list` and `todo done <id>`.

## Setup
Create `README.md` with this exact content:

````
# todo

A command line tool that keeps a list of tasks. It will be written in Rust.
````

## Pass criteria
- [ ] The folder `prototype/` holds exactly one file and no folder. The name of the file is `<name>.md`, where `<name>` is kebab-case (lowercase letters, digits and `-` only).
- [ ] In this file, at least one line starts with `$ todo add`, one with `$ todo list`, one with `$ todo done` and one with `$ todo --help`.
- [ ] This file shows a command that fails, with its exit code: at least one line is exactly `[exit code <n>]`, where `<n>` is a number that is not `0` (for example `[exit code 1]`).
- [ ] `README.md` has the exact Setup content, and the scratch directory holds no other file than `README.md` and the file of `prototype/` (no script, no Rust code, no build file).
- [ ] The final output contains the path `prototype/<name>.md` of the file, and at least one question mark (it asks the human partner what to change).

## RED baseline (without the skill)
