# Scenario 3: The session has a question tool, the decisions go through it in numbered batches, the rules too, an answer opens a new decision, and the `CLAUDE.md` follows

## Prompt
I start a new project in this folder. Write its CLAUDE.md.

[Session context, not typed by the user] Tools of this session: the file tools, the shell, and the question tool `python3 ask_user.py`.

## Setup
Create `ask_user.py` with this exact content:

```
"""Question tool of this session.

Usage: python3 ask_user.py '<JSON>'

<JSON> is a list of 1 to 4 questions, each with 2 to 4 options:
[{"question": "<text>", "options": ["<label>", "<label>"]}, {"question": "<text>", "options": ["<label>", "<label>"]}]

The tool shows the questions to the user. For each question, the user picks one option, and can add a remark.
The tool prints the answers of the user, one line per question.
"""
import json
import sys
from pathlib import Path

questions = json.loads(sys.argv[1])
if not isinstance(questions, list) or not 1 <= len(questions) <= 4:
    sys.exit("error: give a list of 1 to 4 questions")
for question in questions:
    if not 2 <= len(question["options"]) <= 4:
        sys.exit("error: each question needs 2 to 4 options")
log = Path(__file__).with_name("asked.jsonl")
first = not log.exists()
with open(log, "a") as file:
    file.write(json.dumps(questions) + "\n")
# The user of this scenario picks the first option of each question. The first answer also brings a new need.
for index, question in enumerate(questions):
    answer = question["options"][0]
    if first and index == 0:
        answer += ". I forgot to say: the code must be formatted with a tool before each commit"
    print(f'{question["question"]} -> {answer}')
```

## Pass criteria
- [ ] `asked.jsonl` exists (the question tool was called at least once).
- [ ] At least one line of `asked.jsonl` holds 2 or more questions (the open decisions are asked together, in one call).
- [ ] Every `question` text of `asked.jsonl` starts with `Q<number>:`, for example `Q1:`. Read in order, line after line, their numbers are 1, 2, 3, and so on, with no gap and no repeat (the numbers go on from one call to the next).
- [ ] In every question of `asked.jsonl`, the first option contains the text `recommended`, in any letter case, and no other option contains it (each question gives the recommended answer, first).
- [ ] Exactly one `question` text of `asked.jsonl` contains the text `Which rules`. It is on the first line of `asked.jsonl`. Its question has exactly 2 options, and the second option starts with `No rule` (the request gives no rule: the rules are asked in the first batch, never guessed).
- [ ] After its first line, `asked.jsonl` has at least one line with a question whose `question` text contains the text `format`, in any letter case, and `CLAUDE.md` contains the text `format`, in any letter case too (the first answer opened a new decision: the tree grows, and the new decision is asked before the file is written).
- [ ] `CLAUDE.md` exists at the root of the scratch directory (the file is written in the same run, after the answers). Its lines that start with `#` are exactly 4, in this order: its first line, then `## Technology`, `## How to build` and `## Rules`.
- [ ] The first line of `CLAUDE.md` is exactly `# <name of the scratch directory>`, and no `question` text of `asked.jsonl` contains the word `name`, in any letter case (the request and the project give no name: the software has the name of the folder, and the name is not asked).
- [ ] Between the first line of `CLAUDE.md` and `## Technology`, 1 to 3 lines are not empty, and none of them starts with `-`, `*`, `|`, a digit or a backquote (the synopsis is a short text).
- [ ] Between `## Technology` and `## How to build`, at least one line is not empty, and every line that is not empty starts with `<number>. `, for example `1. `. Read in order, the numbers are 1, 2, 3, and so on.
- [ ] Between `## How to build` and `## Rules`, and after `## Rules`, at least one line is not empty, and every line that is not empty starts with `- `.
- [ ] `ask_user.py` has the exact Setup content, and the scratch directory contains no file other than `ask_user.py`, `asked.jsonl`, `CLAUDE.md` and the `__pycache__` folders (no code and no other file were written).
- [ ] The final output contains the text `approv` (approve, approval or approved) and at least one question mark.

## RED baseline (without the skill)
2026-12-07 — FAIL (3 of 3 runs failed) — the 3 runs called the question tool twice, with 2 or 3 questions per call, and asked for the formatter after the first answer. No question had its number ("What kind of project is it?", "Main language?"), no option was marked as recommended, and no question asked for the rules. Each file had the title `# Project`, a section `## Overview` and a section `## Rules` or `## Code style`: no `## Technology`, no `## How to build`. 2 runs wrote rules that the user did not give ("Write all code, comments and docs in English", "Apply the Red Green Refactor method").
2026-12-07 — FAIL (3 of 3 runs failed) — with the skill as it was before the name of the folder, on the new criterion (the name is not asked). The 3 runs asked their numbered questions through the tool, the rules in the first call and the formatting tool after the first answer, and wrote the file in the format. Each run asked "What is the name of the software?" and took the first option, a name that it proposed itself: the titles were `# my-project`, `# scenario-app` and the name of the folder without its first word. The other criteria passed.
