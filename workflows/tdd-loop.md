# Workflow: tdd-loop

tdd-elaborate -> tdd-plan -> tdd-implement -> tdd-summary

## Components
- tdd-elaborate: skill `skills/tdd-elaborate/SKILL.md`
- tdd-plan: skill `skills/tdd-plan/SKILL.md`
- tdd-implement: skill `skills/tdd-implement/SKILL.md`, gate `hooks/tdd_gate.py`
- tdd-developer: agent `agents/tdd-developer.md`
- tdd-reviewer: agent `agents/tdd-reviewer.md`
- tdd-real-tester: agent `agents/tdd-real-tester.md`, only for a feature with a real test
- tdd-summary: skill `skills/tdd-summary/SKILL.md`, done by tdd-implement before the pull request
- tdd-summarizer: agent `agents/tdd-summarizer.md`
