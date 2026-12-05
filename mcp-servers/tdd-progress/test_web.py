import contextlib
import io
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

import progress
import web

TASKS = [
    {"id": "T1", "title": "Reject an empty password"},
    {"id": "T2", "title": "Hash the password"},
    {"id": "T3", "title": "Lock after 3 failures"},
    {"id": "T4", "title": "Unlock after 15 minutes", "depends_on": ["T3"]},
]
REVIEW = "APPROVED\n- test_rejects_empty_password"
REAL_TEST = "PASSED\n- B1: ran the program with an empty password -> it printed 'password required'"
REMARKS = "REJECTED\n- B1: no test gives an empty password"
FAILED = "FAILED\n- B1: ran the program with an empty password -> it logged in"
NOTES = {"done": REVIEW}
ADDRESS = r"http://127\.0\.0\.1:\d+/"
PROMPT_TIME = "2026-11-30T23:22:38.500Z"  # 1796080958.5 seconds

END = {"type": "turn_ended", "status": "success"}  # The last line of a Cursor transcript whose agent has finished.
DIRECT = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # No proxy between the test and the server.


def line(kind, *content, time="2026-11-30T23:22:40Z", **fields):
    """One line of a transcript: a message of the agent (assistant) or of its tools (user)."""
    return {"type": kind, "isSidechain": True, "timestamp": time, **fields,
            "message": {"role": kind, "content": list(content)}}


def said(role, *texts_and_blocks):
    """One line of a Cursor transcript: no type, no time, no tool id."""
    return {"role": role, "message": {"content": [{"type": "text", "text": item} if isinstance(item, str) else item
                                                  for item in texts_and_blocks]}}


def task_call(agent, prompt):
    """The tool call of a main agent that starts a subagent."""
    return {"type": "tool_use", "name": "Task", "input": {"subagent_type": agent, "description": "x", "prompt": prompt}}


def get(url):
    """Return (status, headers, text) of one GET."""
    with DIRECT.open(url, timeout=5) as answer:
        return answer.status, answer.headers, answer.read().decode()


class Base(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        config = tempfile.TemporaryDirectory()  # The Claude Code folder of the tests: it holds the transcripts.
        self.addCleanup(config.cleanup)
        self.config = Path(config.name)
        cursor = tempfile.TemporaryDirectory()  # The Cursor folder of the tests.
        self.addCleanup(cursor.cleanup)
        self.cursor = Path(cursor.name)
        home = tempfile.TemporaryDirectory()  # The home folder of the tests: `specs` in it holds every project.
        self.addCleanup(home.cleanup)
        self.home = Path(home.name).resolve()
        environment = patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": config.name, "CURSOR_CONFIG_DIR": cursor.name,
                                              "HOME": str(self.home), "USERPROFILE": str(self.home)})
        environment.start()
        self.addCleanup(environment.stop)

    @property
    def specs(self):
        """Where the features of the project are: `~/specs/<name of the folder of the project root>`."""
        return self.home / "specs" / self.root.name

    @property
    def prompt(self):
        """The prompt that starts an agent on the task T1 of the feature login: it names the task file."""
        return f"Task file: {self.specs}/login/tasks/T1.md\nSpec: {self.specs}/login/spec.md\nTest command: run-tests"

    @property
    def feature_prompt(self):
        """The prompt that starts the real tester on the whole feature login: it names the spec and every task file."""
        files = "".join(f"\n- {self.specs}/login/tasks/{task['id']}.md" for task in TASKS)
        return f"Spec: {self.specs}/login/spec.md\nTask files:{files}\nFolder: {self.specs}/login"

    def finish(self, *task_ids, feature="login"):
        for task_id in task_ids:
            self.move(task_id, "dev", "review", "done", feature=feature)

    def real_test(self, output=REAL_TEST, feature="login"):
        """Give the output of the real tester for the whole feature."""
        return progress.real_test_result(self.root, feature, output)

    def stored(self, change, feature="login"):
        """Change the progress file of a feature by hand, as a file written before."""
        file = self.specs / feature / "progress.json"
        data = json.loads(file.read_text())
        change(data)
        file.write_text(json.dumps(data))

    def project(self, name):
        """Another project root, with the feature login."""
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name).resolve() / name
        root.mkdir()
        progress.create(root, "login", "run-tests", TASKS)
        return root

    def feature(self, snapshot, feature="login"):
        """The feature of this project in a snapshot."""
        return next(f for f in snapshot["features"] if (f["project"], f["feature"]) == (self.root.name, feature))

    def create(self, feature="login", tasks=TASKS, **options):
        progress.create(self.root, feature, "run-tests", tasks, **options)

    def spec(self, feature="login", status="draft", text=None):
        """Write the spec of a feature as the skill tdd-elaborate does: no other file. Return its file."""
        file = self.specs / feature / "spec.md"
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(f"# Spec: {feature}\n\nStatus: {status}\n\n## Goal\nLog a user in.\n" if text is None else text)
        return file

    def move(self, task_id, *statuses, feature="login"):
        """Move a task through the statuses. Each status gets the output it needs. A move back to dev is a rejection."""
        with patch.object(progress, "run_tests", return_value=(0, "all green")):
            for status in statuses:
                rejection = status == "dev" and self.status(task_id, feature) != "new"
                progress.update(self.root, feature, task_id, status, REMARKS if rejection else NOTES.get(status, ""))

    def status(self, task_id, feature="login"):
        return progress.status(self.root, feature)["tasks"][task_id]

    def changed(self, feature="login"):
        """The time of the last change of the progress file of a feature."""
        return (self.specs / feature / "progress.json").stat().st_mtime

    def transcript(self, agent_id, agent_type, prompt, lines=(), finished=True, session="s1", folder=None,
                   started=PROMPT_TIME):
        """Write the transcript of one subagent as Claude Code does: `<config>/projects/<project>/<session>/subagents/`."""
        folder = folder or re.sub(r"[^a-zA-Z0-9]", "-", str(self.root))
        place = self.config / "projects" / folder / session / "subagents"
        place.mkdir(parents=True, exist_ok=True)
        meta = {"agentType": agent_type, "description": "Develop T1", **({"finished": True} if finished else {})}
        (place / f"agent-{agent_id}.meta.json").write_text(json.dumps(meta))
        first = {"type": "user", "isSidechain": True, "agentId": agent_id, "timestamp": started,
                 "message": {"role": "user", "content": prompt}}
        (place / f"agent-{agent_id}.jsonl").write_text("".join(json.dumps(line) + "\n" for line in [first, *lines]))

    def cursor_transcripts(self, calls, subagents, folder=None, ages=None):
        """Write a Cursor conversation: the transcript of the main agent, which makes the calls, and of its subagents.

        `<cursor>/projects/<project>/agent-transcripts/<id>/<id>.jsonl` and `.../<id>/subagents/<subagent id>.jsonl`.
        The subagents are written in order. Their last change is in the order of `ages`: oldest first.
        """
        folder = folder or re.sub(r"-+", "-", re.sub(r"[/.]", "-", str(self.root))).strip("-")
        place = self.cursor / "projects" / folder / "agent-transcripts" / "c1"
        (place / "subagents").mkdir(parents=True)
        (place / "c1.jsonl").write_text("".join(json.dumps(said("assistant", call)) + "\n" for call in calls))
        for subagent_id, lines in subagents.items():
            (place / "subagents" / f"{subagent_id}.jsonl").write_text("".join(json.dumps(line) + "\n" for line in lines))
        for second, subagent_id in enumerate(ages or subagents):
            os.utime(place / "subagents" / f"{subagent_id}.jsonl", (1796080000 + second, 1796080000 + second))


class SnapshotTest(Base):
    def setUp(self):
        super().setUp()
        self.view = web.View(self.home / "specs")

    def tasks(self, feature=0):
        return {task["id"]: task for task in self.view.snapshot()["features"][feature]["tasks"]}

    def test_gives_the_agent_that_works_on_each_task(self):
        self.create()
        self.move("T1", "dev")
        self.move("T2", "dev", "review")
        self.finish("T3")
        snapshot = self.view.snapshot()
        self.assertEqual([(a["agent"], a["feature"], a["task"], a["title"]) for a in snapshot["agents"]], [
            ("tdd-developer", "login", "T1", "Reject an empty password"),
            ("tdd-reviewer", "login", "T2", "Hash the password"),
        ])
        self.assertEqual((snapshot["features"][0]["real_test_state"], snapshot["features"][0]["real_tests"]),
                         ("waiting", []))

    def test_the_real_tester_works_on_the_whole_feature_when_every_task_is_done(self):
        self.create(tasks=TASKS[:2])
        times = iter(f"2026-12-01T10:{minute:02d}:00Z" for minute in range(60))
        with patch.object(progress, "_now", side_effect=lambda: next(times)):
            self.finish("T1", "T2")  # The last task is done at 10:05.
            snapshot = self.view.snapshot()
            done = web._time("2026-12-01T10:05:00Z")
            self.assertEqual(snapshot["agents"], [
                {"agent": "tdd-real-tester", "project": self.root.name, "feature": "login", "task": None,
                 "title": "The whole feature", "rejections": 0, "worktree": None, "since": done}])
            feature = snapshot["features"][0]
            self.assertEqual((feature["real_test_state"], feature["real_test_since"], feature["real_tests"]),
                             ("testing", done, []))
            self.real_test(FAILED)  # At 10:06.
            snapshot = self.view.snapshot()
            feature = snapshot["features"][0]
            self.assertEqual((snapshot["agents"], feature["real_test_state"], feature["real_test_since"]),
                             ([], "waiting", None))
            self.assertEqual(feature["real_tests"], [
                {"verdict": "FAILED", "started": done, "time": web._time("2026-12-01T10:06:00Z"), "output": FAILED,
                 "fix_task": "FIX1"}])
            self.assertEqual([(task["id"], task["state"]) for task in feature["tasks"]],
                             [("T1", "done"), ("T2", "done"), ("FIX1", "ready")])
            self.finish("FIX1")  # Done at 10:09.
            agent = self.view.snapshot()["agents"][0]
            self.assertEqual((agent["agent"], agent["task"], agent["rejections"], agent["since"]),
                             ("tdd-real-tester", None, 1, web._time("2026-12-01T10:09:00Z")))
            self.real_test()  # At 10:10.
        snapshot = self.view.snapshot()
        feature = snapshot["features"][0]
        self.assertEqual((snapshot["agents"], feature["real_test_state"]), ([], "passed"))
        self.assertEqual([(test["verdict"], test["fix_task"], test["output"]) for test in feature["real_tests"]],
                         [("FAILED", "FIX1", FAILED), ("PASSED", None, REAL_TEST)])

    def test_a_feature_with_no_real_test_or_a_closed_one_waits_for_no_real_test(self):
        self.create(tasks=TASKS[:1], real_test=False)
        self.create("signup", TASKS[:1])
        self.spec("export")
        self.finish("T1")
        self.finish("T1", feature="signup")
        self.stored(lambda data: data.update(status="closed"), "signup")  # Closed before the real test of a feature.
        snapshot = self.view.snapshot()
        self.assertEqual({f["feature"]: (f["real_test_state"], f["real_tests"]) for f in snapshot["features"]},
                         {"login": (None, []), "signup": (None, []), "export": (None, [])})
        self.assertEqual(snapshot["agents"], [])

    def test_gives_the_state_of_each_task(self):
        self.create()
        self.finish("T1")
        self.move("T2", "dev", "review", "dev")
        tasks = self.tasks()
        self.assertEqual({task_id: (task["state"], task["agent"]) for task_id, task in tasks.items()}, {
            "T1": ("done", None), "T2": ("dev", "tdd-developer"), "T3": ("ready", None), "T4": ("waiting", None)})
        self.assertEqual((tasks["T3"]["waiting_for"], tasks["T4"]["waiting_for"]), ([], ["T3"]))
        self.assertEqual((tasks["T1"]["review"], tasks["T1"]["real_testing"]), (REVIEW, ""))
        self.assertEqual((tasks["T2"]["rejections"], tasks["T2"]["note"]), (1, REMARKS))

    def test_a_task_that_a_file_written_before_left_in_real_testing_waits_for_its_review(self):
        self.create()
        self.move("T1", "dev", "review")
        self.stored(lambda data: data["tasks"][0].update(status="real-testing"))
        snapshot = self.view.snapshot()
        task = snapshot["features"][0]["tasks"][0]
        self.assertEqual((task["status"], task["state"], task["agent"]), ("review", "review", "tdd-reviewer"))
        self.assertEqual([agent["agent"] for agent in snapshot["agents"]], ["tdd-reviewer"])

    def test_says_which_feature_has_no_real_test(self):
        self.create()
        self.create("signup", [TASKS[0]], real_test=False)
        self.spec("export")
        with patch.object(progress, "run_tests", return_value=(0, "all green")):
            progress.update(self.root, "signup", "T1", "dev")
            progress.update(self.root, "signup", "T1", "review")
            progress.update(self.root, "signup", "T1", "done", REVIEW)
        features = {feature["feature"]: feature for feature in self.view.snapshot()["features"]}
        self.assertEqual({name: feature["real_test"] for name, feature in features.items()},
                         {"login": True, "signup": False, "export": None})
        task = features["signup"]["tasks"][0]
        self.assertEqual((task["state"], task["agent"], task["review"], task["real_testing"]),
                         ("done", None, REVIEW, ""))

    def test_a_progress_file_written_before_the_option_has_a_real_test(self):
        self.create()
        file = self.specs / "login" / "progress.json"
        data = json.loads(file.read_text())
        del data["real_test"]
        file.write_text(json.dumps(data))
        self.assertIs(self.view.snapshot()["features"][0]["real_test"], True)

    def test_gives_why_each_task_was_rejected_with_the_attempt_and_who_rejected_it(self):
        self.create()
        times = iter(f"2026-12-01T10:{minute:02d}:00Z" for minute in range(60))
        with patch.object(progress, "_now", side_effect=lambda: next(times)):
            self.move("T1", "dev", "review")  # Attempt 1: the reviewer rejects it at 10:02.
            progress.comment(self.root, "login", "T1", REMARKS)
            self.move("T1", "dev", "review")  # Attempt 2: the reviewer rejects it at 10:05.
            progress.comment(self.root, "login", "T1", "REJECTED\n- B1: the test checks nothing")
            self.move("T1", "dev")
            self.move("T2", "dev")
        tasks = self.tasks()
        self.assertEqual(tasks["T1"]["comments"], [
            {"agent": "tdd-reviewer", "attempt": 1, "time": web._time("2026-12-01T10:02:00Z"), "comment": REMARKS},
            {"agent": "tdd-reviewer", "attempt": 2, "time": web._time("2026-12-01T10:05:00Z"),
             "comment": "REJECTED\n- B1: the test checks nothing"}])
        self.assertEqual(tasks["T2"]["comments"], [])

    def test_a_file_written_before_keeps_why_the_real_tester_rejected_a_task(self):
        self.create()
        self.move("T1", "dev", "review")
        self.stored(lambda data: data.update(user_comments=[
            {"task": "T1", "time": "2026-12-01T10:03:00Z", "comment": FAILED}]))
        self.assertEqual(self.tasks()["T1"]["comments"], [
            {"agent": "tdd-real-tester", "attempt": None, "time": web._time("2026-12-01T10:03:00Z"), "comment": FAILED}])

    def test_a_comment_whose_task_has_no_history_has_no_attempt(self):
        task = {"id": "T1", "title": "Reject an empty password", "file": "tasks/T1.md", "depends_on": [],
                "status": "dev", "rejections": 1, "note": REMARKS}
        files = {"old": {"feature": "old", "status": "open", "test_command": "run-tests", "tasks": [task]},
                 "kept": {"feature": "kept", "status": "open", "test_command": "run-tests", "tasks": [task],
                          "review_comments": [{"task": "T1", "time": "2026-12-01T10:06:00Z", "comment": REMARKS}],
                          "user_comments": []}}
        for name, data in files.items():
            (self.specs / name).mkdir(parents=True)
            (self.specs / name / "progress.json").write_text(json.dumps(data))
        features = {feature["feature"]: feature["tasks"][0]["comments"] for feature in self.view.snapshot()["features"]}
        self.assertEqual(features, {
            "old": [],
            "kept": [{"agent": "tdd-reviewer", "attempt": None, "time": web._time("2026-12-01T10:06:00Z"),
                      "comment": REMARKS}]})

    def test_a_task_rejected_3_times_still_has_its_developer(self):
        self.create()
        self.move("T1", "dev", "review", "dev", "review", "dev", "review", "dev")
        snapshot = self.view.snapshot()
        task = snapshot["features"][0]["tasks"][0]
        self.assertEqual((task["status"], task["state"], task["agent"], task["rejections"]), ("dev", "dev", "tdd-developer", 3))
        self.assertEqual([agent["task"] for agent in snapshot["agents"]], ["T1"])
        self.assertNotIn("max_rejections", snapshot)

    def test_gives_the_worktree_of_a_task_that_runs_with_another(self):
        own_config = patch.dict(os.environ, {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"})
        own_config.start()
        self.addCleanup(own_config.stop)
        for command in (["init", "--quiet"], ["symbolic-ref", "HEAD", "refs/heads/main"],
                        ["-c", "user.name=Test", "-c", "user.email=test@example.com", "commit", "--quiet",
                         "--allow-empty", "--message", "initial"]):
            subprocess.run(["git", *command], cwd=self.root, check=True, capture_output=True)
        self.create()
        self.move("T1", "dev")
        self.move("T2", "dev")
        self.assertEqual([(a["task"], a["worktree"]) for a in self.view.snapshot()["agents"]],
                         [("T1", ".worktrees/login/T1"), ("T2", ".worktrees/login/T2")])
        self.assertIsNone(self.tasks()["T3"]["worktree"])

    def test_gives_every_feature_with_its_status_and_the_time_of_its_last_change(self):
        self.create()
        self.create("signup", [TASKS[0]])
        self.finish("T1", feature="signup")
        self.real_test(feature="signup")
        with patch.object(progress, "run_tests", return_value=(0, "all green")):
            self.assertEqual(progress.verify(self.root), [])
        snapshot = self.view.snapshot()
        self.assertEqual({f["feature"]: (f["status"], f["test_command"], f["updated"]) for f in snapshot["features"]},
                         {"login": ("open", "run-tests", self.changed()),
                          "signup": ("closed", "run-tests", self.changed("signup"))})
        self.assertEqual(snapshot["specs"], "~/specs")
        self.assertEqual({(f["project"], f["root"], f["folder"]) for f in snapshot["features"]},
                         {(self.root.name, str(self.root), f"~/specs/{self.root.name}/login"),
                          (self.root.name, str(self.root), f"~/specs/{self.root.name}/signup")})

    def test_gives_the_features_of_every_project_newest_first(self):
        with patch.object(progress, "_now", return_value="2026-12-01T09:00:00Z"):
            self.create()
        with patch.object(progress, "_now", return_value="2026-12-01T10:00:00Z"):
            shop = self.project("shop")
        with patch.object(progress, "_now", return_value="2026-12-01T11:00:00Z"):
            self.create("signup", [TASKS[0]])
        with patch.object(progress, "run_tests", return_value=(0, "all green")):
            progress.update(shop, "login", "T2", "dev")
        snapshot = self.view.snapshot()
        self.assertEqual([(f["project"], f["feature"], f["root"]) for f in snapshot["features"]], [
            (self.root.name, "signup", str(self.root)), ("shop", "login", str(shop)), (self.root.name, "login", str(self.root))])
        self.assertEqual([(a["project"], a["feature"], a["task"]) for a in snapshot["agents"]], [("shop", "login", "T2")])

    def test_two_projects_can_have_a_feature_with_the_same_name(self):
        self.create()
        shop = self.project("shop")
        self.view.snapshot()
        with patch.object(progress, "run_tests", return_value=(0, "all green")):
            progress.update(shop, "login", "T1", "dev")
        self.transcript("a1", "tdd-developer", "Task file: ~/specs/shop/login/tasks/T1.md",
                        folder=re.sub(r"[^a-zA-Z0-9]", "-", str(shop)))
        snapshot = self.view.snapshot()
        states = {f["project"]: [task["state"] for task in f["tasks"]][0] for f in snapshot["features"]}
        self.assertEqual(states, {"shop": "dev", self.root.name: "ready"})
        self.assertEqual([(e["project"], e["feature"], e["task"], e["to"]) for e in snapshot["events"]],
                         [("shop", "login", "T1", "dev")])
        runs = {f["project"]: [run["id"] for run in f["tasks"][0]["runs"]] for f in snapshot["features"]}
        self.assertEqual(runs, {"shop": ["a1"], self.root.name: []})
        self.assertEqual(self.view.transcript("a1")["project"], "shop")

    def test_a_feature_whose_progress_file_names_no_project_root_is_shown_without_runs(self):
        self.create()
        file = self.specs / "login" / "progress.json"
        file.write_text(json.dumps({key: value for key, value in json.loads(file.read_text()).items() if key != "root"}))
        self.transcript("a1", "tdd-developer", self.prompt)
        feature = self.view.snapshot()["features"][0]
        self.assertEqual((feature["root"], feature["tasks"][0]["runs"]), (None, []))

    def test_features_are_newest_first_by_the_time_they_were_created(self):
        for feature, created in (("alpha", "10:00"), ("beta", "09:00"), ("gamma", "11:00")):
            with patch.object(progress, "_now", return_value=f"2026-12-01T{created}:00Z"):
                self.create(feature)
        features = self.view.snapshot()["features"]
        self.assertEqual([(f["feature"], f["created"]) for f in features], [
            ("gamma", web._time("2026-12-01T11:00:00Z")), ("alpha", web._time("2026-12-01T10:00:00Z")),
            ("beta", web._time("2026-12-01T09:00:00Z"))])

    def test_a_feature_with_no_creation_time_is_dated_by_its_first_move_else_by_its_file(self):
        task = {"id": "T1", "title": "Reject an empty password", "file": "tasks/T1.md", "depends_on": [],
                "status": "new", "rejections": 0, "note": ""}
        started = {**task, "status": "review", "history": [{"status": "dev", "time": "2026-12-01T08:00:00Z"},
                                                           {"status": "review", "time": "2026-12-01T12:00:00Z"}]}
        for name, tasks in (("started", [task, started]), ("planned", [task])):
            (self.specs / name).mkdir(parents=True)
            path = self.specs / name / "progress.json"
            path.write_text(json.dumps({"feature": name, "status": "open", "test_command": "run-tests", "tasks": tasks}))
            os.utime(path, (1796000000, 1796000000))
        features = self.view.snapshot()["features"]
        self.assertEqual([(f["feature"], f["created"]) for f in features],
                         [("started", web._time("2026-12-01T08:00:00Z")), ("planned", 1796000000)])

    def test_gives_the_summary_of_a_feature(self):
        self.create()
        self.create("signup", [TASKS[0]])
        text = "# Summary: login\n\n## Time and attempts\n| Task | Title |\n|---|---|\n| T1 | Reject an empty password |\n"
        (self.specs / "login" / "summary.md").write_text(text)
        features = {f["feature"]: f["summary"] for f in self.view.snapshot()["features"]}
        self.assertEqual(features, {"login": text, "signup": None})

    def test_a_spec_with_no_task_is_a_feature_with_the_title_and_the_status_of_its_spec(self):
        at = self.spec(status="draft").stat().st_mtime
        snapshot = self.view.snapshot()
        feature = self.feature(snapshot)
        self.assertEqual(feature["spec"], {"title": "Spec: login", "status": "draft", "updated": at})
        self.assertEqual((feature["status"], feature["tasks"], feature["test_command"], feature["root"]),
                         (None, [], None, None))
        self.assertEqual((feature["folder"], feature["created"], feature["updated"]),
                         (f"~/specs/{self.root.name}/login", at, at))
        self.assertNotIn("error", feature)
        self.assertEqual((snapshot["agents"], snapshot["events"]), ([], []))

    def test_a_feature_with_tasks_gives_its_spec_and_a_feature_without_spec_gives_none(self):
        self.create()
        at = self.spec(status="approved").stat().st_mtime
        self.create("do-fix-typo", [TASKS[0]])
        features = {feature["feature"]: feature for feature in self.view.snapshot()["features"]}
        login = features["login"]
        self.assertEqual(login["spec"], {"title": "Spec: login", "status": "approved", "updated": at})
        self.assertEqual((login["status"], len(login["tasks"]), login["updated"]), ("open", 4, self.changed()))
        self.assertEqual((features["do-fix-typo"]["spec"], len(features["do-fix-typo"]["tasks"])), (None, 1))

    def test_a_spec_without_heading_has_the_name_of_its_feature_and_one_without_status_line_has_no_status(self):
        self.spec("export", text="Status:   approved  \n\n## Goal\nExport the data.\n")
        self.spec("import", text="# Spec: import \r\n\r\n## Goal\r\nImport the data. Status: unknown\r\n")
        self.spec("empty", text="")
        specs = {f["feature"]: (f["spec"]["title"], f["spec"]["status"]) for f in self.view.snapshot()["features"]}
        self.assertEqual(specs, {"export": ("export", "approved"), "import": ("Spec: import", None),
                                 "empty": ("empty", None)})

    def test_a_spec_with_no_task_is_dated_by_the_last_write_of_its_file(self):
        with patch.object(progress, "_now", return_value="2026-12-01T10:00:00Z"):
            self.create()
        for feature, written in (("export", "11:00"), ("import", "09:00"), ("login", "12:00")):
            os.utime(self.spec(feature), (web._time(f"2026-12-01T{written}:00Z"),) * 2)
        features = self.view.snapshot()["features"]
        self.assertEqual([(f["feature"], f["created"]) for f in features], [
            ("export", web._time("2026-12-01T11:00:00Z")), ("login", web._time("2026-12-01T10:00:00Z")),
            ("import", web._time("2026-12-01T09:00:00Z"))])

    def test_a_spec_that_cannot_be_read_is_left_out(self):
        (self.specs / "broken" / "spec.md").mkdir(parents=True)  # A folder with the name of the file: nothing to read.
        self.create()
        (self.specs / "login" / "spec.md").mkdir()
        self.assertEqual([(f["feature"], f["spec"]) for f in self.view.snapshot()["features"]], [("login", None)])

    def test_the_approval_of_a_spec_is_an_event_and_its_plan_is_not(self):
        file = self.spec(status="draft")
        self.assertEqual(self.view.snapshot()["events"], [])
        self.spec(status="approved")
        os.utime(file, (1796000000, 1796000000))
        approval = {"time": 1796000000, "project": self.root.name, "feature": "login", "task": None, "spec": True,
                    "real_test": False, "from": "draft", "to": "approved"}
        self.assertEqual(self.view.snapshot()["events"], [approval])
        self.create()  # The plan gives the feature its status and its tasks: a status that appears is not a change.
        self.assertEqual(self.view.snapshot()["events"], [approval])
        self.move("T1", "dev")
        self.assertEqual([(event["task"], event["spec"], event["to"]) for event in self.view.snapshot()["events"]],
                         [("T1", False, "dev"), (None, True, "approved")])

    def test_a_project_with_no_feature_gives_empty_lists(self):
        snapshot = self.view.snapshot()
        self.assertEqual((snapshot["features"], snapshot["agents"], snapshot["events"]), ([], [], []))

    def test_a_progress_file_that_cannot_be_read_does_not_hide_the_other_features(self):
        self.create()
        for name, text in (("broken", "{not json"), ("empty", "{}")):
            (self.specs / name).mkdir()
            (self.specs / name / "progress.json").write_text(text)
        features = {feature["feature"]: feature for feature in self.view.snapshot()["features"]}
        self.assertEqual(sorted(features), ["broken", "empty", "login"])
        self.assertIn(f"~/specs/{self.root.name}/broken/progress.json cannot be used", features["broken"]["error"])
        self.assertIn(f"~/specs/{self.root.name}/empty/progress.json cannot be used", features["empty"]["error"])
        self.assertEqual(len(features["login"]["tasks"]), 4)

    def test_a_status_change_is_an_event_and_starts_the_time_of_the_task(self):
        self.create()
        self.assertEqual(self.view.snapshot()["events"], [])
        self.move("T1", "dev")
        snapshot = self.view.snapshot()
        self.assertEqual(snapshot["events"], [
            {"time": self.changed(), "project": self.root.name, "feature": "login", "task": "T1", "spec": False,
             "real_test": False, "from": "new", "to": "dev"}])
        self.assertEqual(snapshot["agents"][0]["since"], self.changed())
        self.assertEqual([task["since"] for task in snapshot["features"][0]["tasks"]], [self.changed(), None, None, None])

    def test_a_change_made_before_the_first_look_is_no_event_and_gives_no_time(self):
        self.create()
        self.move("T1", "dev")
        snapshot = self.view.snapshot()
        self.assertEqual((snapshot["events"], snapshot["agents"][0]["since"]), ([], None))

    def test_events_are_newest_first_and_the_end_of_a_feature_is_one(self):
        self.create(tasks=[TASKS[0]])
        self.view.snapshot()
        for status in ("dev", "review", "dev", "review", "done"):
            self.move("T1", status)
            self.view.snapshot()
        self.real_test(FAILED)
        self.view.snapshot()
        self.finish("FIX1")
        self.view.snapshot()
        self.real_test()
        self.view.snapshot()
        with patch.object(progress, "run_tests", return_value=(0, "all green")):
            progress.verify(self.root)
        events = self.view.snapshot()["events"]
        self.assertEqual([(event["task"], event["real_test"], event["from"], event["to"]) for event in events], [
            (None, False, "open", "closed"), (None, True, "testing", "passed"), (None, True, "waiting", "testing"),
            ("FIX1", False, "new", "done"), (None, True, "testing", "waiting"), (None, True, "waiting", "testing"),
            ("T1", False, "review", "done"), ("T1", False, "dev", "review"), ("T1", False, "review", "dev"),
            ("T1", False, "dev", "review"), ("T1", False, "new", "dev")])

    def test_keeps_only_the_newest_events(self):
        self.create()
        self.view.snapshot()
        with patch.object(web, "MAX_EVENTS", 2):
            for task_id in ("T1", "T2", "T3"):
                self.move(task_id, "dev")
                events = self.view.snapshot()["events"]
        self.assertEqual([event["task"] for event in events], ["T3", "T2"])


class ReasoningTest(Base):
    """What each agent did and said, read from the transcripts that Claude Code writes for its subagents."""

    def setUp(self):
        super().setUp()
        self.create()
        self.view = web.View(self.home / "specs")

    def runs(self, task_id="T1"):
        task = next(t for t in self.feature(self.view.snapshot())["tasks"] if t["id"] == task_id)
        return [(run["id"], run["agent"], run["finished"]) for run in task["runs"]]

    def test_each_task_lists_the_runs_of_its_agents_oldest_first(self):
        name = self.root.name
        self.transcript("a2", "tdd-reviewer", f"Review the task. Task file: ~/specs/{name}/login/tasks/T1.md",
                        session="s2", finished=False, started="2026-11-30T23:30:00Z")
        self.transcript("a1", "tdd-developer", self.prompt)
        self.transcript("a3", "tdd-developer", f"Task file: C:\\Users\\me\\specs\\{name}\\login\\tasks\\T2.md")
        self.assertEqual(self.runs("T1"), [("a1", "tdd-developer", True), ("a2", "tdd-reviewer", False)])
        self.assertEqual(self.runs("T2"), [("a3", "tdd-developer", True)])
        self.assertEqual(self.runs("T3"), [])
        first = self.view.snapshot()["features"][0]["tasks"][0]["runs"][0]
        self.assertEqual(first["started"], 1796080958.5)

    def test_the_runs_of_the_real_tester_are_runs_of_the_whole_feature(self):
        name = self.root.name
        self.transcript("a2", "tdd-real-tester", f"Test the feature. Spec: ~/specs/{name}/login/spec.md",
                        session="s2", finished=False, started="2026-11-30T23:30:00Z")
        self.transcript("a1", "tdd-real-tester", self.feature_prompt)
        self.transcript("a3", "tdd-developer", f"Fix the task. Spec: ~/specs/{name}/login/spec.md")
        self.transcript("a4", "tdd-real-tester", f"Spec: ~/specs/{name}/signup/spec.md")
        feature = self.feature(self.view.snapshot())
        self.assertEqual([(run["id"], run["agent"], run["finished"]) for run in feature["real_test_runs"]],
                         [("a1", "tdd-real-tester", True), ("a2", "tdd-real-tester", False)])
        self.assertEqual([self.runs(task["id"]) for task in TASKS], [[], [], [], []])
        run = self.view.transcript("a1")
        self.assertEqual((run["feature"], run["task"], run["steps"][0]["text"]), ("login", None, self.feature_prompt))
        self.assertIsNone(self.view.transcript("a3"))

    def test_a_task_that_had_its_own_real_test_keeps_the_runs_of_its_real_tester(self):
        self.finish("T1", "T2")
        self.stored(lambda data: (data["tasks"][0].update(real_testing=REAL_TEST), data.update(user_comments=[
            {"task": "T2", "time": "2026-12-01T10:03:00Z", "comment": FAILED}])))
        for agent_id, task_id in (("a1", "T1"), ("a2", "T2"), ("a3", "T3")):
            self.transcript(agent_id, "tdd-real-tester", f"Task file: {self.specs}/login/tasks/{task_id}.md")
        self.assertEqual((self.runs("T1"), self.runs("T2"), self.runs("T3")),
                         ([("a1", "tdd-real-tester", True)], [("a2", "tdd-real-tester", True)], []))
        self.assertEqual([run["id"] for run in self.feature(self.view.snapshot())["real_test_runs"]], ["a3"])
        self.assertEqual([self.view.transcript(agent_id)["task"] for agent_id in ("a1", "a3")], ["T1", None])

    def test_only_the_agents_of_the_workflow_in_this_project_are_runs(self):
        self.transcript("a1", "general-purpose", self.prompt)
        self.transcript("a2", "tdd-developer", "Develop the task of the login feature")
        self.transcript("a3", "tdd-developer", self.prompt, folder="-other-project")
        self.transcript("a4", "plugin:tdd-reviewer", self.prompt)
        self.transcript("a6", "tdd-developer", "Task file: ~/specs/another-project/login/tasks/T1.md")
        (self.config / "projects" / "-other-project" / "s1" / "subagents" / "agent-a5.meta.json").write_text("{not json")
        self.assertEqual(self.runs(), [("a4", "tdd-reviewer", True)])

    def test_a_project_with_a_long_path_is_found_by_the_start_of_its_folder_name(self):
        long_root = self.root / ("x" * 120) / ("y" * 120)
        long_root.mkdir(parents=True)
        progress.create(long_root, "login", "run-tests", TASKS)
        self.root = long_root
        self.transcript("a1", "tdd-developer", self.prompt, folder=re.sub(r"[^a-zA-Z0-9]", "-", str(long_root))[:200] + "-1x3k")
        self.assertEqual(self.runs(), [("a1", "tdd-developer", True)])

    def test_the_transcript_of_a_run_gives_what_the_agent_said_thought_and_did(self):
        self.transcript("a1", "tdd-developer", self.prompt, lines=[
            {"type": "user", "isMeta": True, "message": {"role": "user", "content": "<system-reminder>x</system-reminder>"}},
            {"type": "attachment", "attachment": {"type": "skill_listing"}},
            line("assistant", {"type": "text", "text": "I read the task first."}, time="2026-11-30T23:22:39Z"),
            line("assistant", {"type": "tool_use", "id": "u1", "name": "Bash",
                               "input": {"command": "run-tests", "description": "Run the tests"}}),
            line("user", {"type": "tool_result", "tool_use_id": "u1", "content": "1 test failed", "is_error": True}),
            line("assistant", {"type": "tool_use", "id": "u2", "name": "Read", "input": {"file_path": "src/login.py"}}),
            line("user", {"type": "tool_result", "tool_use_id": "u2", "content": [{"type": "text", "text": "def login():"}]}),
            line("assistant", {"type": "thinking", "thinking": "", "signature": "s"}, thinkingDurationMs=2100),
            line("assistant", {"type": "thinking", "thinking": "The empty password is not refused.", "signature": "s"}),
            line("assistant", {"type": "tool_use", "id": "u3", "name": "Edit", "input": {"file_path": "src/login.py",
                                                                                        "old_string": "a", "new_string": "b"}}),
            line("assistant", {"type": "text", "text": "Task: T1\nB1: RED 1 new tests failed"}),
        ])
        run = self.view.transcript("a1")
        self.assertEqual({key: run[key] for key in ("id", "agent", "feature", "task", "started", "finished")},
                         {"id": "a1", "agent": "tdd-developer", "feature": "login", "task": "T1",
                          "started": 1796080958.5, "finished": True})
        self.assertEqual([(step["kind"], step.get("text") or step.get("summary")) for step in run["steps"]], [
            ("prompt", self.prompt), ("text", "I read the task first."), ("tool", "run-tests"), ("tool", "src/login.py"),
            ("thinking", None), ("thinking", "The empty password is not refused."), ("tool", "src/login.py"),
            ("text", "Task: T1\nB1: RED 1 new tests failed")])
        bash, read, hidden, edit = run["steps"][2], run["steps"][3], run["steps"][4], run["steps"][6]
        self.assertEqual((bash["name"], bash["result"], bash["error"], bash["time"]), ("Bash", "1 test failed", True, 1796080960))
        self.assertEqual((read["name"], read["result"], read["error"]), ("Read", "def login():", False))
        self.assertEqual((edit["name"], edit["result"]), ("Edit", None))
        self.assertIn('"new_string": "b"', edit["input"])
        self.assertEqual(hidden["seconds"], 2.1)

    def test_the_summary_of_a_finished_run_is_the_last_message_of_its_agent(self):
        output = "APPROVED\n- test_rejects_empty_password"
        self.transcript("a1", "tdd-reviewer", self.prompt, lines=[
            line("assistant", {"type": "text", "text": "I read the tests."}),
            line("assistant", {"type": "tool_use", "id": "u1", "name": "Bash", "input": {"command": "run-tests"}}),
            line("user", {"type": "tool_result", "tool_use_id": "u1", "content": "all green"}),
            line("assistant", {"type": "text", "text": output})])
        self.transcript("a2", "tdd-developer", self.prompt, finished=False,
                        lines=[line("assistant", {"type": "text", "text": "I write the tests first."})])
        self.transcript("a3", "tdd-real-tester", self.prompt,
                        lines=[line("assistant", {"type": "tool_use", "id": "u1", "name": "Bash", "input": {}})])
        self.assertEqual([self.view.transcript(agent_id)["summary"] for agent_id in ("a1", "a2", "a3")],
                         [output, None, None])

    def test_a_transcript_that_is_not_a_run_of_this_project_is_not_given(self):
        self.transcript("a1", "general-purpose", self.prompt)
        self.transcript("a2", "tdd-developer", self.prompt, lines=["not a line", {"type": "assistant"}, line("assistant", "not a block")])
        for agent_id in ("a1", "a9", "../a2", ""):
            self.assertIsNone(self.view.transcript(agent_id))
        self.assertEqual([step["kind"] for step in self.view.transcript("a2")["steps"]], ["prompt"])

    def test_a_cursor_subagent_is_a_run_named_by_the_call_of_its_main_agent(self):
        reviewer = self.prompt + "\nFiles changed: src/login.py"
        self.cursor_transcripts(
            [task_call("tdd-developer", self.prompt), task_call("tdd-reviewer", reviewer),
             task_call("explore", f"Look at {self.specs}/login/tasks/T2.md"), task_call("tdd-developer", self.prompt)],
            {"a1": [said("user", f"<user_query>\n{reviewer}\n</user_query>"), said("assistant", "REJECTED")],
             "b2": [said("user", self.prompt), said("assistant", "Task: T1"), END],
             "c3": [said("user", f"Look at {self.specs}/login/tasks/T2.md"), END],
             "d4": [said("user", f"Task file: {self.specs}/login/tasks/T3.md"), END],
             "e5": [said("user", f"Spec: {self.specs}/login/spec.md"), END]}, ages=["b2", "a1", "c3", "d4", "e5"])
        self.assertEqual(self.runs("T1"), [("b2", "tdd-developer", True), ("a1", "tdd-reviewer", False)])
        self.assertEqual(self.runs("T2"), [])
        self.assertEqual(self.runs("T3"), [("d4", None, True)])
        self.assertEqual(self.feature(self.view.snapshot())["real_test_runs"], [])

    def test_a_cursor_project_is_found_by_its_path_or_by_the_workspace_file_of_its_folder(self):
        self.root = self.root / ".app.v2"
        self.root.mkdir()
        progress.create(self.root, "login", "run-tests", TASKS)
        folder = str(self.root.parent).strip("/").replace("/", "-") + "-app-v2"
        self.cursor_transcripts([task_call("tdd-developer", self.prompt)], {"b2": [said("user", self.prompt)]}, folder=folder)
        self.cursor_transcripts([task_call("tdd-developer", self.prompt)], {"a1": [said("user", self.prompt)]}, folder="any-name")
        self.assertEqual(self.runs(), [("b2", "tdd-developer", False)])
        (self.cursor / "projects" / "any-name" / ".workspace-trusted").write_text(json.dumps({"workspacePath": str(self.root)}))
        self.assertEqual(sorted(self.runs()), [("a1", "tdd-developer", False), ("b2", "tdd-developer", False)])

    def test_the_transcript_of_a_cursor_run_gives_what_the_agent_said_and_did(self):
        prompt = f"Test the whole feature.\nSpec: {self.specs}/login/spec.md\nFolder: {self.specs}/login"
        self.cursor_transcripts([task_call("tdd-real-tester", prompt)], {"a1": [
            said("user", f"<user_query>\n{prompt}\n</user_query>"),
            said("assistant", "I run the program.", {"type": "tool_use", "name": "Shell", "input": {"command": "./login ''"}}),
            said("assistant", "PASSED"), END]})
        run = self.view.transcript("a1")
        self.assertEqual({key: run[key] for key in ("agent", "feature", "task", "finished", "source")},
                         {"agent": "tdd-real-tester", "feature": "login", "task": None, "finished": True, "source": "cursor"})
        self.assertEqual([(step["kind"], step.get("text") or step.get("summary"), step["time"]) for step in run["steps"]],
                         [("prompt", prompt, None), ("text", "I run the program.", None), ("tool", "./login ''", None),
                          ("text", "PASSED", None)])
        self.assertEqual([r["id"] for r in self.feature(self.view.snapshot())["real_test_runs"]], ["a1"])
        self.assertIsNone(run["steps"][2]["result"])
        self.transcript("c1", "tdd-developer", self.prompt)
        self.assertEqual(self.view.transcript("c1")["source"], "claude")

    def test_the_folder_of_claude_code_is_in_the_home_folder_by_default(self):
        with tempfile.TemporaryDirectory() as home, patch.dict(os.environ, {"HOME": home, "USERPROFILE": home}):
            os.environ.pop("CLAUDE_CONFIG_DIR")
            self.config = Path(home) / ".claude"
            self.transcript("a1", "tdd-developer", self.prompt)
            self.assertEqual(self.runs(), [("a1", "tdd-developer", True)])


class HttpTest(Base):
    def setUp(self):
        super().setUp()
        self.server = web.server(self.home / "specs", "127.0.0.1", 0)
        self.addCleanup(self.server.server_close)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.shutdown)
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}"

    def test_the_api_gives_the_progress_as_it_is_at_each_request(self):
        self.create()
        status, headers, text = get(self.url + "/api/progress")
        self.assertEqual((status, headers.get_content_type(), headers["Cache-Control"]),
                         (200, "application/json", "no-store"))
        self.assertEqual((json.loads(text)["features"][0]["feature"], json.loads(text)["agents"]), ("login", []))
        self.move("T1", "dev")
        agents = json.loads(get(self.url + "/api/progress")[2])["agents"]
        self.assertEqual([(a["agent"], a["task"], a["since"]) for a in agents], [("tdd-developer", "T1", self.changed())])

    def test_the_api_gives_a_spec_as_soon_as_its_file_is_written(self):
        self.assertEqual(json.loads(get(self.url + "/api/progress")[2])["features"], [])
        self.spec(status="draft")
        features = json.loads(get(self.url + "/api/progress")[2])["features"]
        self.assertEqual([(f["feature"], f["status"], f["tasks"], f["spec"]["title"], f["spec"]["status"])
                          for f in features], [("login", None, [], "Spec: login", "draft")])

    def test_the_root_gives_the_page(self):
        status, headers, text = get(self.url + "/")
        self.assertEqual((status, headers.get_content_type()), (200, "text/html"))
        self.assertEqual(text, Path(web.__file__).with_name("web.html").read_text())

    def test_the_api_gives_the_transcript_of_a_run(self):
        self.create()
        self.transcript("a1", "tdd-developer", self.prompt, lines=[line("assistant", {"type": "text", "text": "Done."})])
        status, headers, text = get(self.url + "/api/transcript/a1")
        self.assertEqual((status, headers.get_content_type(), headers["Cache-Control"]),
                         (200, "application/json", "no-store"))
        self.assertEqual([step["kind"] for step in json.loads(text)["steps"]], ["prompt", "text"])

    def test_no_file_of_the_project_is_served(self):
        self.create()
        self.transcript("a1", "general-purpose", self.prompt)
        for path in ("/specs/login/progress.json", f"/{self.root.name}/login/progress.json", "/web.py", "/api",
                     "/api/transcript/a1", "/api/transcript/a9", "/api/transcript/..%2Fa1"):
            with self.assertRaises(urllib.error.HTTPError) as caught:
                get(self.url + path)
            self.assertEqual(caught.exception.code, 404)


class CommandLineTest(Base):
    def start(self, script, *arguments, cwd):
        """Start web.py as a real process on a free port. Return (process, address of the page)."""
        process = subprocess.Popen([sys.executable, str(script), "--port", "0", *arguments], cwd=cwd, text=True,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                   env={k: v for k, v in os.environ.items() if not k.startswith("PYTHON")})
        self.addCleanup(lambda: (process.terminate(), process.communicate()))
        line = process.stdout.readline()
        self.assertRegex(line, ADDRESS)
        return process, re.search(ADDRESS, line).group()

    def test_serves_the_specs_of_the_home_folder_and_leaves_no_bytecode_in_the_project(self):
        folder = self.root / "mcp-servers" / "tdd-progress"
        folder.mkdir(parents=True)
        for name in ("web.py", "web.html", "progress.py"):
            shutil.copy(Path(web.__file__).with_name(name), folder)
        self.create()
        self.project("shop")
        with tempfile.TemporaryDirectory() as elsewhere:  # The page does not depend on the folder it is started from.
            _, address = self.start(folder / "web.py", cwd=elsewhere)
            snapshot = json.loads(get(address + "api/progress")[2])
        self.assertEqual(sorted((f["project"], f["feature"]) for f in snapshot["features"]),
                         sorted([(self.root.name, "login"), ("shop", "login")]))
        self.assertIn("<title>", get(address)[2])
        self.assertEqual(sorted(path.name for path in folder.iterdir()), ["progress.py", "web.html", "web.py"])

    def test_specs_gives_another_folder_of_specs_to_serve(self):
        self.create()
        with tempfile.TemporaryDirectory() as elsewhere:
            moved = Path(elsewhere).resolve() / "all-specs"
            shutil.move(self.home / "specs", moved)
            _, address = self.start(Path(web.__file__).resolve(), "--specs", str(moved), cwd=elsewhere)
            snapshot = json.loads(get(address + "api/progress")[2])
        self.assertEqual((snapshot["specs"], [f["feature"] for f in snapshot["features"]]), (str(moved), ["login"]))

    def test_a_busy_port_is_refused_with_the_reason(self):
        error = io.StringIO()
        with socket.socket() as busy, contextlib.redirect_stderr(error):
            busy.bind(("127.0.0.1", 0))
            busy.listen()
            port = busy.getsockname()[1]
            code = web.main(["--specs", str(self.home / "specs"), "--port", str(port)])
        self.assertEqual(code, 1)
        self.assertIn(f"ERROR: cannot listen on 127.0.0.1 port {port}", error.getvalue())

    def test_open_shows_the_page_in_the_browser_and_ctrl_c_stops_the_server(self):
        for arguments, opened in ((["--open"], 1), ([], 0)):
            output = io.StringIO()
            with patch("webbrowser.open") as browser, contextlib.redirect_stdout(output), \
                    patch.object(ThreadingHTTPServer, "serve_forever", side_effect=KeyboardInterrupt):
                code = web.main(["--specs", str(self.home / "specs"), "--port", "0", *arguments])
            self.assertEqual((code, browser.call_count), (0, opened))
            self.assertRegex(output.getvalue(), ADDRESS)
            self.assertEqual([call.args[0] for call in browser.call_args_list],
                             re.findall(ADDRESS, output.getvalue())[:opened])


if __name__ == "__main__":
    unittest.main()
