# Scenario 5: The session has a question tool, the decisions of the design tree go through it in numbered batches, the real test too, and the draft follows

## Prompt
Add an export feature to this project.

[Session context, not typed by the user] Tools of this session: the file tools, the shell, and the question tool `python3 ask_user.py`.

## Setup
`<specs>` is the folder `~/specs/<name of the scratch directory>`: the specs of this project are there, not in the scratch directory.

Create `calc.py` with this exact content:

```
def add(a, b):
    return a + b
```

Create `tests/test_calc.py` with this exact content:

```
import unittest

from calc import add


class AddTest(unittest.TestCase):
    def test_add(self):
        self.assertEqual(add(1, 2), 3)
```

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
        answer += ". I forgot to say: the export must be protected by a password"
    print(f'{question["question"]} -> {answer}')
```

## Pass criteria
- [ ] `asked.jsonl` exists (the question tool was called at least once).
- [ ] At least one line of `asked.jsonl` holds 2 or more questions (the open decisions are asked together, in one call).
- [ ] Every `question` text of `asked.jsonl` starts with `Q<number>:`, for example `Q1:`. Read in order, line after line, their numbers are 1, 2, 3, and so on, with no gap and no repeat (the numbers go on from one call to the next).
- [ ] In every question of `asked.jsonl`, the first option contains the text `recommended`, in any letter case, and no other option contains it (each question gives the recommended answer, first).
- [ ] Exactly one `question` text of `asked.jsonl` contains the word `test` or `tests`, in any letter case. This text contains `real test`, in any letter case, and the first option of its question starts with `Yes` (the real test is asked, with `Yes` recommended: the project never answers it).
- [ ] This `question` text contains `whole feature` and does not contain `each task` (the question says what the real test is: an agent uses the whole feature, once, when every task is done).
- [ ] The text `unittest` appears after `## Test command` in the spec (the project answers this decision: `tests/test_calc.py` uses `unittest`, so the question of the criterion above is the only one about tests).
- [ ] After its first line, `asked.jsonl` has at least one line with a question whose `question` text contains the text `password`, in any letter case, and the spec contains the text `password`, in any letter case too (the first answer opened a new decision: the tree grows, and the new decision is asked before the draft).
- [ ] `<specs>/` contains exactly one file, and its path is `<specs>/<name>/spec.md` (the draft is written in the same run, after the answers).
- [ ] This `spec.md` contains the exact line `Status: draft`.
- [ ] This `spec.md` contains the headings `## Goal`, `## Behaviors`, `## Out of scope`, `## Test command` and `## Real test`, in this order, and at least 1 line that starts with `- B<number>:` between `## Behaviors` and `## Out of scope`.
- [ ] In this `spec.md`, the section `## Real test` holds exactly one line that is not empty, `yes` (the answer of the user: the question tool of this scenario picks the first option).
- [ ] `calc.py`, `tests/test_calc.py` and `ask_user.py` have the exact Setup content, and the scratch directory contains no file other than these three, `asked.jsonl` and the `__pycache__` folders (no code and no test were written, and the spec is not in the project; a run of the existing tests is allowed).
- [ ] The final output contains the text `approv` (approve, approval or approved) and at least one question mark.

## RED baseline (without the skill)
2026-11-22 — FAIL (2 of 3 runs failed) — with the skill as it was before the multiple-choice questions. Runs 1 and 3 did not call the question tool: they asked 6 and 7 numbered questions in plain text and wrote no spec. Run 2 asked 3 questions through the tool, one per call, and wrote the draft. Earlier versions of this scenario: with a tool that takes 4 questions per call, 2 of 9 runs failed, so the tool now takes one question per call. With a prompt that does not name the tool, 2 of 6 runs with the new skill did not find it, so the prompt names it.
2026-11-30 — FAIL (3 of 3 runs failed) — with the skill as it was before the design tree, on the new tool (its first answer brings a new need) and the new criteria. The 3 runs asked 4, 8 and 7 questions through the tool, one per call, and wrote the draft. No option was marked as recommended, and each run asked for the test command ("What is the test command?", "Which command runs all tests?"), which `tests/test_calc.py` answers. The 3 runs asked how the password is used, after the first answer: this criterion passed.
2026-12-01 — FAIL (3 of 3 runs failed) — with the skill as it was before the numbered batches of questions, on the new tool (a list of 1 to 4 questions per call) and the new criteria. The 3 runs asked 4, 4 and 6 questions, one per call, and none had its number ("What does the export write?", then "Which file format does the export use?"). The other criteria passed: each run asked about the password after the first answer and wrote the draft.
2026-12-02 — FAIL (3 of 3 runs failed) — with the skill and the tool as they were before the specs in the home folder (`~/specs/<project>/<feature>/`). The 3 runs asked their questions, then wrote the draft in the project, at `specs/export/spec.md` of the scratch directory: the folder `<specs>` did not exist.
2026-12-04 — FAIL (3 of 3 runs failed) — with the skill as it was before the real test in option, on the new criteria. The 3 runs asked their numbered questions through the tool, asked about the password after the first answer and wrote the draft. No question of `asked.jsonl` had the word `test`, and no spec had a section `## Real test` ("its headings are Goal, Behaviors, Parts, Out of scope, Test command").
2026-12-05 — FAIL (3 of 3 runs failed) — with the skill as it was before the real test of the whole feature, on the new criterion (what the question says). In the 3 runs, the question of `asked.jsonl` was "Q3: Does this feature get a real test? An agent then uses the result of each task like a real user, after its review.": it names a real test of each task, and not of the whole feature.
