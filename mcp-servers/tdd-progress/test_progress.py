import contextlib
import io
import json
import os
import shutil
import subprocess
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import progress

TASKS = [
    {"id": "T1", "title": "Reject an empty password"},
    {"id": "T2", "title": "Hash the password"},
    {"id": "T3", "title": "Lock after 3 failures", "depends_on": ["T1", "T2"]},
]
PASS, FAIL = (0, "all green"), (1, "test_lock ... FAILED")
REVIEW = "APPROVED\n- test_rejects_empty_password"
REAL_TEST = "PASSED\n- B1: ran the program with an empty password -> it printed 'password required'"
NOTES = {"real-testing": REVIEW, "done": REAL_TEST}
CLOSED = "The human partner tested it by hand: no review and no real test."
ALONE = [TASKS[0], {**TASKS[1], "depends_on": ["T1"]}]  # One task at a time: each one is worked in the project root.


class Base(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)
        own_home = patch.dict(os.environ, {"HOME": str(self.home), "USERPROFILE": str(self.home)})
        own_home.start()
        self.addCleanup(own_home.stop)

    @property
    def specs(self):
        """Where the tool keeps the features of the project: `~/specs/<name of the folder of the project root>`."""
        return self.home / "specs" / self.root.resolve().name

    def create(self, feature="login", tasks=TASKS, command="run-tests", **options):
        return progress.create(self.root, feature, command, tasks, **options)

    def move(self, task_id, *statuses, feature="login", note=None, tests=PASS):
        """Move a task through the statuses. Without a note, each status gets the output it needs."""
        with patch.object(progress, "run_tests", return_value=tests) as run:
            for status in statuses:
                text = NOTES.get(status, "") if note is None else note
                result = progress.update(self.root, feature, task_id, status, text)
        return result, run

    def finish(self, task_id, **options):
        return self.move(task_id, "dev", "review", "real-testing", "done", **options)

    def close(self, task_id, note=CLOSED, feature="login", tests=PASS):
        """Close a task directly. Return (the result, the mock of the test command)."""
        with patch.object(progress, "run_tests", return_value=tests) as run:
            return progress.close_task(self.root, feature, task_id, note), run

    def stored(self, feature="login"):
        return json.loads((self.specs / feature / "progress.json").read_text())

    def refused(self, text, call, *args, **kwargs):
        with self.assertRaises(progress.ProgressError) as caught:
            call(*args, **kwargs)
        self.assertIn(text, str(caught.exception))


def git(folder, *arguments):
    return subprocess.run(["git", *arguments], cwd=folder, capture_output=True, text=True, check=True).stdout.strip()


class GitBase(Base):
    """The project root is a git repository on the branch main, with one commit and the remote origin."""

    def setUp(self):
        super().setUp()
        own_config = patch.dict(os.environ, {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"})
        own_config.start()
        self.addCleanup(own_config.stop)
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.remote = Path(folder.name)
        for place, option in ((self.root, "--quiet"), (self.remote, "--bare")):
            git(place, "init", "--quiet", option)
            git(place, "symbolic-ref", "HEAD", "refs/heads/main")
        git(self.root, "config", "user.name", "Test")
        git(self.root, "config", "user.email", "test@example.com")
        (self.root / "README.md").write_text("project\n")
        git(self.root, "add", "--all")
        git(self.root, "commit", "--quiet", "--message", "initial")
        git(self.root, "remote", "add", "origin", str(self.remote))
        git(self.root, "push", "--quiet", "origin", "main")

    def subjects(self, branch="HEAD", place=None):
        return git(place or self.root, "log", "--format=%s", branch).splitlines()

    def refuse_every_commit(self):
        hook = self.root / ".git" / "hooks" / "pre-commit"
        hook.parent.mkdir(exist_ok=True)
        hook.write_text("#!/bin/sh\necho 'lint failed'\nexit 1\n")
        hook.chmod(0o755)


class CreateTest(Base):
    def test_writes_open_feature_with_new_tasks(self):
        self.create()
        data = self.stored()
        self.assertEqual((data["feature"], data["status"], data["test_command"]), ("login", "open", "run-tests"))
        self.assertEqual(data["tasks"][0], {
            "id": "T1", "title": "Reject an empty password", "file": "tasks/T1.md",
            "depends_on": [], "status": "new", "rejections": 0, "note": "",
        })
        self.assertEqual(data["tasks"][2]["depends_on"], ["T1", "T2"])
        self.assertEqual((data["review_comments"], data["user_comments"]), ([], []))

    def test_writes_the_feature_in_the_specs_folder_of_the_home_not_in_the_project(self):
        self.create()
        self.assertTrue((self.home / "specs" / self.root.name / "login" / "progress.json").is_file())
        self.assertEqual(self.stored()["root"], str(self.root.resolve()))
        self.assertEqual(list(self.root.iterdir()), [])

    def test_keeps_the_time_the_feature_was_created(self):
        with patch.object(progress, "_now", return_value="2026-12-01T09:00:00Z"):
            self.create()
        self.assertEqual(self.stored()["created"], "2026-12-01T09:00:00Z")

    def test_refuses_bad_feature_name(self):
        for name in ("../login", "My Feature", ""):
            self.refused("kebab-case", self.create, feature=name)

    def test_refuses_bad_task_lists(self):
        self.refused("at least one task", self.create, tasks=[])
        self.refused("duplicate", self.create, tasks=[TASKS[0], TASKS[0]])
        self.refused("title", self.create, tasks=[{"id": "T1"}])
        self.refused("unknown task 'T9'", self.create, tasks=[{"id": "T1", "title": "a", "depends_on": ["T9"]}])
        self.refused("test command", self.create, command=" ")

    def test_refuses_dependency_cycle(self):
        cycle = [
            {"id": "T1", "title": "a", "depends_on": ["T2"]},
            {"id": "T2", "title": "b", "depends_on": ["T1"]},
        ]
        self.refused("cycle", self.create, tasks=cycle)
        self.refused("cycle", self.create, tasks=[{"id": "T1", "title": "a", "depends_on": ["T1"]}])

    def test_overwrites_only_a_feature_that_has_not_started(self):
        self.create()
        self.create(tasks=TASKS[:1])
        self.assertEqual(len(self.stored()["tasks"]), 1)
        self.move("T1", "dev")
        self.refused("already started", self.create)


class NextTest(Base):
    def test_ready_tasks_have_all_dependencies_done(self):
        self.create()
        result = progress.next_tasks(self.root, "login")
        self.assertEqual([t["id"] for t in result["ready"]], ["T1", "T2"])
        self.assertEqual(result["ready"][0]["path"], str(self.specs / "login" / "tasks" / "T1.md"))
        self.assertEqual(result["folder"], str(self.specs / "login"))
        self.assertEqual((result["waiting"], result["finished"]), (["T3"], False))
        self.assertEqual(result["test_command"], "run-tests")

    def test_dependent_task_becomes_ready_and_feature_finishes(self):
        self.create()
        self.finish("T1")
        self.move("T2", "dev", "review")
        result = progress.next_tasks(self.root, "login")
        self.assertEqual((result["ready"], [t["id"] for t in result["review"]]), ([], ["T2"]))
        self.move("T2", "real-testing")
        result = progress.next_tasks(self.root, "login")
        self.assertEqual((result["review"], [t["id"] for t in result["real-testing"]]), ([], ["T2"]))
        self.move("T2", "done")
        self.assertEqual([t["id"] for t in progress.next_tasks(self.root, "login")["ready"]], ["T3"])
        self.finish("T3")
        self.assertTrue(progress.next_tasks(self.root, "login")["finished"])


class UpdateTest(Base):
    def test_follows_new_dev_review_real_testing_done(self):
        self.create()
        result, run = self.finish("T1")
        self.assertEqual(result["status"], "done")
        self.assertEqual(self.stored()["tasks"][0]["status"], "done")
        run.assert_called_once_with("run-tests", self.root)

    def test_refuses_skipped_or_backward_status(self):
        self.create()
        self.refused("allowed: dev", self.move, "T1", "review")
        self.refused("allowed: dev", self.move, "T1", "done")
        self.move("T1", "dev", "review")
        self.refused("allowed: real-testing, dev", self.move, "T1", "done")
        self.move("T1", "real-testing", "done")
        self.refused("allowed: none", self.move, "T1", "dev")

    def test_refuses_dev_while_a_dependency_is_not_done(self):
        self.create()
        self.finish("T1")
        self.refused("T2", self.move, "T3", "dev")
        self.assertEqual(self.stored()["tasks"][2]["status"], "new")

    def test_real_testing_needs_the_reviewer_output_and_keeps_it(self):
        self.create()
        self.move("T1", "dev", "review")
        self.refused("APPROVED", self.move, "T1", "real-testing", note="")
        self.refused("APPROVED", self.move, "T1", "real-testing", note="Looks fine.")
        self.assertEqual(self.stored()["tasks"][0]["status"], "review")
        _, run = self.move("T1", "real-testing")
        self.assertEqual(self.stored()["tasks"][0]["review"], REVIEW)
        run.assert_not_called()

    def test_done_needs_the_real_tester_output_and_keeps_it(self):
        self.create()
        self.move("T1", "dev", "review", "real-testing")
        self.refused("PASSED", self.move, "T1", "done", note="")
        self.refused("PASSED", self.move, "T1", "done", note=REVIEW)
        self.assertEqual(self.stored()["tasks"][0]["status"], "real-testing")
        self.move("T1", "done")
        task = self.stored()["tasks"][0]
        self.assertEqual((task["review"], task["real_testing"], task["note"]), (REVIEW, REAL_TEST, ""))

    def test_refuses_done_while_the_tests_fail(self):
        self.create()
        self.move("T1", "dev", "review", "real-testing")
        self.refused("test_lock ... FAILED", self.move, "T1", "done", tests=FAIL)
        self.assertEqual(self.stored()["tasks"][0]["status"], "real-testing")

    def test_rejection_needs_a_note_and_has_no_limit(self):
        self.create()
        self.move("T1", "dev", "review")
        self.refused("note", self.move, "T1", "dev", note=" ")
        result, run = self.move("T1", "dev", note="No test for the empty string.")
        self.assertEqual(result["rejections"], 1)
        self.assertNotIn("escalate", result)
        self.assertEqual(self.stored()["tasks"][0]["note"], "No test for the empty string.")
        run.assert_not_called()
        self.move("T1", "review", "real-testing")
        self.refused("note", self.move, "T1", "dev", note="")
        result, _ = self.move("T1", "dev", note="The program prints nothing.")
        self.assertEqual((result["rejections"], result["note"]), (2, "The program prints nothing."))
        for _ in range(3):
            result, _ = self.move("T1", "review", "dev", note="Still missing.")
        self.assertEqual((result["rejections"], result["status"]), (5, "dev"))
        listed = progress.next_tasks(self.root, "login")
        self.assertEqual([t["id"] for t in listed["dev"]], ["T1"])
        self.assertNotIn("escalated", listed)
        self.assertEqual(self.move("T1", "review", "real-testing", "done")[0]["status"], "done")

    def test_refuses_unknown_feature_task_and_status(self):
        self.refused("no progress file", self.move, "T1", "dev")
        self.create()
        self.refused("unknown task 'T9'", self.move, "T9", "dev")
        self.refused("unknown status", self.move, "T1", "started")

    @unittest.skipIf(os.name == "nt", "needs a file lock")
    def test_updates_made_at_the_same_time_are_all_recorded(self):
        self.create()
        load = progress._load

        def slow_load(*arguments):
            data = load(*arguments)
            time.sleep(0.05)
            return data

        with patch.object(progress, "_load", slow_load):
            threads = [threading.Thread(target=progress.update, args=(self.root, "login", task_id, "dev"))
                       for task_id in ("T1", "T2")]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join()
        self.assertEqual([task["status"] for task in self.stored()["tasks"]], ["dev", "dev", "new"])


class RealTestTest(Base):
    """The real test is an option of the feature: with `real_test` false, an approved task goes from review to done."""

    def set(self, real_test, feature="login"):
        return progress.set_real_test(self.root, feature, real_test)

    def test_a_feature_has_a_real_test_unless_it_is_created_without(self):
        self.create()
        self.create(feature="signup", real_test=False)
        self.assertEqual((self.stored()["real_test"], self.stored("signup")["real_test"]), (True, False))
        self.assertEqual([progress.next_tasks(self.root, name)["real_test"] for name in ("login", "signup")],
                         [True, False])
        self.assertEqual([summary["real_test"] for summary in progress.status(self.root)], [True, False])
        self.refused("real_test is true or false", self.create, feature="other", real_test="no")
        self.assertFalse((self.specs / "other").exists())

    def test_without_real_test_an_approved_task_goes_from_review_to_done(self):
        self.create(real_test=False)
        self.move("T1", "dev", "review")
        self.refused("APPROVED", self.move, "T1", "done", note="")
        self.refused("APPROVED", self.move, "T1", "done", note=REAL_TEST)
        self.assertEqual(self.stored()["tasks"][0]["status"], "review")
        result, run = self.move("T1", "done", note=REVIEW)
        task = self.stored()["tasks"][0]
        self.assertEqual((result["status"], task["status"], task["review"]), ("done", "done", REVIEW))
        self.assertNotIn("real_testing", task)
        self.assertEqual([entry["status"] for entry in task["history"]], ["dev", "review", "done"])
        run.assert_called_once_with("run-tests", self.root)

    def test_without_real_test_the_status_real_testing_is_refused_and_the_review_still_rejects(self):
        self.create(real_test=False)
        self.move("T1", "dev", "review")
        self.refused("allowed: done, dev", self.move, "T1", "real-testing")
        self.refused("feature 'login' has no real test", self.move, "T1", "real-testing")
        self.refused("test_lock ... FAILED", self.move, "T1", "done", note=REVIEW, tests=FAIL)
        self.assertEqual(self.stored()["tasks"][0]["status"], "review")
        result, _ = self.move("T1", "dev", note="No test for the empty string.")
        self.assertEqual((result["status"], result["rejections"]), ("dev", 1))
        self.assertEqual(self.move("T1", "review", "done", note=REVIEW)[0]["status"], "done")

    def test_the_real_test_of_a_feature_is_turned_off_then_on(self):
        self.create()
        self.assertEqual(self.set(False), {"feature": "login", "real_test": False})
        self.assertFalse(self.stored()["real_test"])
        self.move("T1", "dev", "review")
        self.assertEqual(self.move("T1", "done", note=REVIEW)[0]["status"], "done")
        self.assertEqual(self.set(True), {"feature": "login", "real_test": True})
        self.move("T2", "dev", "review")
        self.refused("allowed: real-testing, dev", self.move, "T2", "done", note=REVIEW)
        self.assertEqual(self.move("T2", "real-testing", "done")[0]["status"], "done")
        self.assertEqual([task["status"] for task in self.stored()["tasks"]], ["done", "done", "new"])

    def test_a_task_that_is_already_in_real_testing_finishes_its_real_test(self):
        self.create()
        self.move("T1", "dev", "review", "real-testing")
        self.set(False)
        self.refused("PASSED", self.move, "T1", "done", note=REVIEW)
        self.move("T1", "dev", note=FAILED)
        self.move("T1", "review")
        self.assertEqual(self.move("T1", "done", note=REVIEW)[0]["status"], "done")

    def test_refuses_a_value_that_is_not_true_or_false_an_unknown_feature_and_a_closed_feature(self):
        self.refused("no progress file for feature 'login'", self.set, False)
        self.create(tasks=TASKS[:1])
        self.refused("real_test is true or false", self.set, "off")
        self.finish("T1")
        with patch.object(progress, "run_tests", return_value=PASS):
            progress.close_feature(self.root, "login")
        self.refused("feature 'login' is closed", self.set, False)
        self.assertTrue(self.stored()["real_test"])

    def test_a_progress_file_written_before_the_option_has_a_real_test(self):
        self.create()
        data = self.stored()
        del data["real_test"]
        (self.specs / "login" / "progress.json").write_text(json.dumps(data, indent=2) + "\n")
        self.assertTrue(progress.next_tasks(self.root, "login")["real_test"])
        self.assertTrue(progress.status(self.root, "login")["real_test"])
        self.move("T1", "dev", "review")
        self.refused("allowed: real-testing, dev", self.move, "T1", "done", note=REVIEW)
        self.assertEqual(self.move("T1", "real-testing", "done")[0]["status"], "done")

    def test_the_dashboard_says_that_a_feature_has_no_real_test(self):
        self.create(tasks=TASKS[:1], real_test=False)
        self.create(feature="signup", tasks=TASKS[:1])
        lines = progress.dashboard(self.root).splitlines()
        self.assertEqual((lines[0], lines[4]), ("login (open, no real test): 0 of 1 tasks done",
                                                "signup (open): 0 of 1 tasks done"))

    def test_the_summary_of_a_feature_with_no_real_test_has_no_column_of_the_real_tester(self):
        self.create(tasks=ALONE, real_test=False)
        with patch.object(progress, "_now", side_effect=T1_TIMES[:3]):
            self.move("T1", "dev", "review")
            self.move("T1", "done", note=REVIEW)
        result = progress.summary(self.root, "login")
        self.assertFalse(result["real_test"])
        self.assertEqual(result["tasks"][0]["seconds_by_status"], {"dev": 600, "review": 120, "real-testing": 0})
        self.assertEqual(result["table"].splitlines()[:4], [
            "| Task | Title | Attempts | Time | Developer | Reviewer |",
            "|---|---|---|---|---|---|",
            "| T1 | Reject an empty password | 1 | 12m 00s | 10m 00s | 2m 00s |",
            "| T2 | Hash the password | 0 | unknown | unknown | unknown |"])

    def test_the_summary_keeps_the_column_of_the_real_tester_when_a_task_had_a_real_test(self):
        self.create(tasks=ALONE)
        with patch.object(progress, "_now", side_effect=T1_TIMES[:4]):
            self.move("T1", "dev", "review", "real-testing", "done")
        self.assertTrue(progress.summary(self.root, "login")["real_test"])
        self.set(False)
        result = progress.summary(self.root, "login")
        self.assertFalse(result["real_test"])
        self.assertEqual(result["table"].splitlines()[:3], [
            "| Task | Title | Attempts | Time | Developer | Reviewer | Real tester |",
            "|---|---|---|---|---|---|---|",
            "| T1 | Reject an empty password | 1 | 20m 00s | 10m 00s | 2m 00s | 8m 00s |"])


T1_TIMES = ["2026-12-01T10:00:00Z", "2026-12-01T10:10:00Z", "2026-12-01T10:12:00Z", "2026-12-01T10:20:00Z",
            "2026-12-01T10:25:00Z", "2026-12-01T10:30:00Z"]  # dev, review, dev, review, real-testing, done
T2_TIMES = ["2026-12-01T10:30:00Z", "2026-12-01T10:40:00Z", "2026-12-01T10:42:00Z", "2026-12-01T10:45:00Z",
            "2026-12-01T10:50:30Z", "2026-12-01T10:51:00Z", "2026-12-01T10:55:00Z"]  # ... real-testing, dev, ...
REJECTED = "REJECTED\n- tests/test_login.py: no test for B1 -> add a test with an empty password"
FAILED = "FAILED\n- B3: ran the program 4 times -> it did not lock -> it locks after 3 failures"


class HistoryTest(Base):
    def test_each_move_keeps_its_status_and_its_time(self):
        self.create()
        with patch.object(progress, "_now", side_effect=T1_TIMES[:3]):
            self.move("T1", "dev", "review")
            self.move("T1", "dev", note="No test.")
        self.assertEqual(self.stored()["tasks"][0]["history"], [
            {"status": "dev", "time": T1_TIMES[0]}, {"status": "review", "time": T1_TIMES[1]},
            {"status": "dev", "time": T1_TIMES[2]}])
        self.assertNotIn("history", self.stored()["tasks"][1])

    def test_a_refused_move_keeps_no_time(self):
        self.create()
        self.move("T1", "dev", "review", "real-testing")
        self.refused("test_lock ... FAILED", self.move, "T1", "done", tests=FAIL)
        self.assertEqual([entry["status"] for entry in self.stored()["tasks"][0]["history"]],
                         ["dev", "review", "real-testing"])

    def test_the_time_is_utc_to_the_second(self):
        self.assertRegex(progress._now(), r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")


class CloseTaskTest(Base):
    def test_moves_a_task_to_done_from_every_status_with_no_agent_output(self):
        self.create(tasks=[{"id": f"T{number}", "title": f"Task {number}"} for number in range(1, 5)])
        self.move("T2", "dev")
        self.move("T3", "dev", "review")
        self.move("T4", "dev", "review", "real-testing")
        for task_id, status in (("T1", "new"), ("T2", "dev"), ("T3", "review"), ("T4", "real-testing")):
            self.assertEqual(progress.status(self.root, "login")["tasks"][task_id], status)
            result, run = self.close(task_id)
            self.assertEqual((result["id"], result["status"], result["commit"]), (task_id, "done", ""))
            run.assert_called_once_with("run-tests", self.root)
        self.assertEqual([task["status"] for task in self.stored()["tasks"]], ["done"] * 4)
        self.assertTrue(progress.next_tasks(self.root, "login")["finished"])

    def test_keeps_the_note_and_the_time_and_no_output_of_an_agent(self):
        self.create()
        with patch.object(progress, "_now", side_effect=T1_TIMES[:2]):
            self.move("T1", "dev")
            result, _ = self.close("T1", note=f"  {CLOSED}  ")
        task = self.stored()["tasks"][0]
        self.assertEqual((result["closed"], task["closed"]), (CLOSED, CLOSED))
        self.assertEqual(task["history"], [{"status": "dev", "time": T1_TIMES[0]},
                                           {"status": "done", "time": T1_TIMES[1]}])
        self.assertEqual({"review", "real_testing"} & task.keys(), set())

    def test_needs_a_note(self):
        self.create()
        self.move("T1", "dev")
        for note in ("", " \n"):
            self.refused("needs a note", self.close, "T1", note=note)
        task = self.stored()["tasks"][0]
        self.assertEqual((task["status"], "closed" in task), ("dev", False))

    def test_refuses_while_the_tests_fail(self):
        self.create()
        self.move("T1", "dev")
        self.refused("test_lock ... FAILED", self.close, "T1", tests=FAIL)
        task = self.stored()["tasks"][0]
        self.assertEqual((task["status"], "closed" in task, len(task["history"])), ("dev", False, 1))

    def test_refuses_a_new_task_while_a_dependency_is_not_done(self):
        self.create()
        self.refused("not done: T1, T2", self.close, "T3")
        self.assertEqual(self.stored()["tasks"][2]["status"], "new")
        self.close("T1")
        self.close("T2")
        self.assertEqual([task["id"] for task in progress.next_tasks(self.root, "login")["ready"]], ["T3"])
        self.assertEqual(self.close("T3")[0]["status"], "done")

    def test_refuses_a_done_task_an_unknown_task_and_a_closed_feature(self):
        self.refused("no progress file", self.close, "T1")
        self.create(tasks=ALONE)
        self.refused("unknown task 'T9'", self.close, "T9")
        self.finish("T1")
        self.refused("task 'T1' is already done", self.close, "T1")
        data = self.stored()
        data["status"] = "closed"
        (self.specs / "login" / "progress.json").write_text(json.dumps(data, indent=2) + "\n")
        self.refused("feature 'login' is closed", self.close, "T2")
        self.assertEqual(self.stored()["tasks"][1]["status"], "new")


class CloseFeatureTest(Base):
    def close_feature(self, feature="login", tests=PASS):
        """Close a feature. Return (the result, the mock of the test command)."""
        with patch.object(progress, "run_tests", return_value=tests) as run:
            return progress.close_feature(self.root, feature), run

    def test_closes_a_feature_whose_tasks_are_all_done_when_the_tests_pass(self):
        self.create(tasks=TASKS[:1])
        self.close("T1")
        result, run = self.close_feature()
        self.assertEqual((result["feature"], result["status"], result["finished"]), ("login", "closed", True))
        self.assertEqual(self.stored()["status"], "closed")
        run.assert_called_once()

    def test_refuses_while_a_task_is_not_done_and_runs_no_test(self):
        self.create(tasks=ALONE)
        self.finish("T1")
        with patch.object(progress, "run_tests", return_value=PASS) as run:
            self.refused("login: task T2 is 'new', not 'done'", progress.close_feature, self.root, "login")
        run.assert_not_called()
        self.assertEqual(self.stored()["status"], "open")

    def test_refuses_while_the_tests_fail(self):
        self.create(tasks=TASKS[:1])
        self.finish("T1")
        with patch.object(progress, "run_tests", return_value=FAIL):
            self.refused("login: test command failed: run-tests", progress.close_feature, self.root, "login")
        self.assertEqual(self.stored()["status"], "open")

    def test_a_closed_feature_stays_closed_and_an_unknown_feature_is_refused(self):
        self.create(tasks=TASKS[:1])
        self.finish("T1")
        self.close_feature()
        result, run = self.close_feature()
        self.assertEqual((result["status"], self.stored()["status"]), ("closed", "closed"))
        run.assert_not_called()
        self.refused("no progress file for feature 'signup'", progress.close_feature, self.root, "signup")


class CommentTest(Base):
    def comment(self, task_id, author, text, time=T1_TIMES[0]):
        with patch.object(progress, "_now", return_value=time):
            return progress.comment(self.root, "login", task_id, author, text)

    def test_a_review_comment_and_a_user_comment_each_go_in_their_own_list(self):
        self.create()
        self.move("T1", "dev", "review")
        result = self.comment("T1", "review", f"  {REJECTED}  ")
        self.assertEqual(result, {"feature": "login", "task": "T1", "time": T1_TIMES[0], "comment": REJECTED})
        self.comment("T2", "user", FAILED, time=T1_TIMES[1])
        self.comment("T1", "review", "REJECTED\n- second remark", time=T1_TIMES[2])
        data = self.stored()
        self.assertEqual(data["review_comments"], [
            {"task": "T1", "time": T1_TIMES[0], "comment": REJECTED},
            {"task": "T1", "time": T1_TIMES[2], "comment": "REJECTED\n- second remark"}])
        self.assertEqual(data["user_comments"], [{"task": "T2", "time": T1_TIMES[1], "comment": FAILED}])
        self.assertEqual([task["status"] for task in data["tasks"]], ["review", "new", "new"])

    def test_a_progress_file_written_before_the_lists_gets_them(self):
        self.create()
        data = self.stored()
        del data["review_comments"], data["user_comments"]
        (self.specs / "login" / "progress.json").write_text(json.dumps(data, indent=2) + "\n")
        self.comment("T1", "user", FAILED)
        self.assertEqual(list(self.stored())[-1], "user_comments")
        self.assertEqual(self.stored()["user_comments"][0]["comment"], FAILED)

    def test_refuses_an_empty_comment_an_unknown_task_or_author_and_a_closed_feature(self):
        self.create(tasks=TASKS[:1])
        self.refused("empty", self.comment, "T1", "review", " ")
        self.refused("unknown task 'T9'", self.comment, "T9", "review", REJECTED)
        self.refused("review, user", self.comment, "T1", "tester", REJECTED)
        self.finish("T1")
        with patch.object(progress, "run_tests", return_value=PASS):
            progress.verify(self.root)
        self.refused("closed", self.comment, "T1", "user", FAILED)
        self.assertEqual((self.stored()["review_comments"], self.stored()["user_comments"]), ([], []))

    def test_refuses_a_comment_that_is_not_a_rejection(self):
        self.create(tasks=TASKS[:1])
        self.refused("first line is REJECTED", self.comment, "T1", "review", "APPROVED\n- test_a\n- test_b")
        self.refused("first line is FAILED", self.comment, "T1", "user", "PASSED\n- B1: ran it -> ok")
        self.refused("first line is REJECTED", self.comment, "T1", "review", FAILED)
        self.assertEqual((self.stored()["review_comments"], self.stored()["user_comments"]), ([], []))


class SummaryTest(Base):
    def run_feature(self):
        """T1 is rejected once by the reviewer, T2 once by the real tester, then both are done."""
        self.create(tasks=ALONE)
        with patch.object(progress, "_now", side_effect=T1_TIMES + T2_TIMES + T2_TIMES[3:4]):
            self.move("T1", "dev", "review")
            self.move("T1", "dev", note=REJECTED)
            self.move("T1", "review", "real-testing", "done")
            self.move("T2", "dev", "review", "real-testing")
            self.move("T2", "dev", note=FAILED)
            self.move("T2", "review", "real-testing", "done")
            progress.comment(self.root, "login", "T2", "user", FAILED)
        with patch.object(progress, "_now", return_value=T1_TIMES[2]):
            progress.comment(self.root, "login", "T1", "review", REJECTED)

    def test_gives_the_attempts_the_time_and_the_comments_of_each_task(self):
        self.run_feature()
        result = progress.summary(self.root, "login")
        self.assertEqual({key: result[key] for key in ("feature", "status", "finished", "seconds")},
                         {"feature": "login", "status": "open", "finished": True, "seconds": 3300})
        self.assertEqual(result["tasks"], [
            {"id": "T1", "title": "Reject an empty password", "status": "done", "attempts": 2, "rejections": 1,
             "seconds": 1800, "seconds_by_status": {"dev": 1080, "review": 420, "real-testing": 300}, "closed": "",
             "review_comments": [{"time": T1_TIMES[2], "comment": REJECTED}], "user_comments": []},
            {"id": "T2", "title": "Hash the password", "status": "done", "attempts": 2, "rejections": 1,
             "seconds": 1500, "seconds_by_status": {"dev": 930, "review": 150, "real-testing": 420}, "closed": "",
             "review_comments": [], "user_comments": [{"time": T2_TIMES[3], "comment": FAILED}]},
        ])
        self.assertEqual(result["table"].splitlines(), [
            "| Task | Title | Attempts | Time | Developer | Reviewer | Real tester |",
            "|---|---|---|---|---|---|---|",
            "| T1 | Reject an empty password | 2 | 30m 00s | 18m 00s | 7m 00s | 5m 00s |",
            "| T2 | Hash the password | 2 | 25m 00s | 15m 30s | 2m 30s | 7m 00s |",
            "",
            "Total time: 55m 00s, from the first start to the last done.",
        ])

    def test_a_time_that_the_history_does_not_hold_is_unknown(self):
        self.create(tasks=ALONE)
        data = self.stored()
        data["tasks"][0].update(status="done", rejections=1)  # Developed before the tool kept the times.
        (self.specs / "login" / "progress.json").write_text(json.dumps(data, indent=2) + "\n")
        self.move("T2", "dev")
        tasks = progress.summary(self.root, "login")["tasks"]
        self.assertEqual([(t["attempts"], t["seconds"], t["seconds_by_status"]) for t in tasks],
                         [(2, None, None), (1, None, None)])
        result = progress.summary(self.root, "login")
        self.assertEqual((result["seconds"], result["finished"]), (None, False))
        self.assertEqual(result["table"].splitlines()[2:], [
            "| T1 | Reject an empty password | 2 | unknown | unknown | unknown | unknown |",
            "| T2 | Hash the password | 1 | unknown | unknown | unknown | unknown |",
            "",
            "Total time: unknown, from the first start to the last done.",
        ])

    def test_a_task_not_started_has_no_attempt_and_a_long_time_counts_the_hours(self):
        self.create(tasks=ALONE)
        with patch.object(progress, "_now", side_effect=["2026-12-01T08:00:00Z", "2026-12-01T09:30:05Z",
                                                         "2026-12-01T09:30:50Z", "2026-12-01T10:00:00Z"]):
            self.finish("T1")
        rows = progress.summary(self.root, "login")["table"].splitlines()
        self.assertEqual(rows[2:4], ["| T1 | Reject an empty password | 1 | 2h 00m | 1h 30m | 45s | 29m 10s |",
                                     "| T2 | Hash the password | 0 | unknown | unknown | unknown | unknown |"])

    def test_a_task_closed_directly_gives_its_note_and_counts_only_the_runs_of_the_developer(self):
        self.create(tasks=ALONE)
        with patch.object(progress, "_now", side_effect=T1_TIMES[:3]):
            self.close("T1")
            self.move("T2", "dev")
            self.close("T2")
        tasks = progress.summary(self.root, "login")["tasks"]
        self.assertEqual([(t["closed"], t["attempts"], t["seconds"], t["seconds_by_status"]) for t in tasks], [
            (CLOSED, 0, None, None), (CLOSED, 1, 120, {"dev": 120, "review": 0, "real-testing": 0})])
        self.assertEqual(progress.summary(self.root, "login")["table"].splitlines()[2:4], [
            "| T1 | Reject an empty password | 0 | unknown | unknown | unknown | unknown |",
            "| T2 | Hash the password | 1 | 2m 00s | 2m 00s | 0s | 0s |"])


class BranchTest(GitBase):
    def branch(self):
        return git(self.root, "symbolic-ref", "--short", "HEAD")

    def test_dev_on_the_default_branch_starts_the_feature_branch(self):
        self.create()
        self.move("T1", "dev")
        self.assertEqual(self.branch(), "feature/login")
        self.move("T2", "dev")
        self.assertEqual(self.branch(), "feature/login")

    def test_dev_on_another_branch_keeps_it(self):
        git(self.root, "checkout", "--quiet", "-b", "work")
        self.create()
        self.move("T1", "dev")
        self.assertEqual(self.branch(), "work")

    def test_the_default_branch_is_the_one_origin_names(self):
        git(self.root, "checkout", "--quiet", "-b", "trunk")
        git(self.root, "update-ref", "refs/remotes/origin/trunk", "HEAD")
        git(self.root, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/trunk")
        self.create()
        self.move("T1", "dev")
        self.assertEqual(self.branch(), "feature/login")
        git(self.root, "checkout", "--quiet", "main")
        self.move("T2", "dev")
        self.assertEqual(self.branch(), "main")

    def test_refuses_dev_when_the_feature_branch_cannot_be_created(self):
        git(self.root, "branch", "feature/login")
        self.create()
        self.refused("feature/login", self.move, "T1", "dev")
        self.assertEqual((self.branch(), self.stored()["tasks"][0]["status"]), ("main", "new"))

    def test_a_new_task_closed_directly_on_the_default_branch_starts_the_feature_branch(self):
        self.create(tasks=ALONE)
        (self.root / "password.py").write_text("def check(): ...\n")
        self.close("T1")
        self.assertEqual((self.branch(), self.subjects()[0]), ("feature/login", "login T1: Reject an empty password"))
        self.assertEqual(self.subjects("main"), ["initial"])


class CommitTest(GitBase):
    def test_done_commits_the_work_of_the_task_with_its_id(self):
        self.create(tasks=ALONE)
        self.move("T1", "dev")
        (self.root / "password.py").write_text("def check(): ...\n")
        result, _ = self.move("T1", "review", "real-testing", "done")
        self.assertEqual(self.subjects(), ["login T1: Reject an empty password", "initial"])
        self.assertEqual(result["commit"], git(self.root, "rev-parse", "--short", "HEAD"))
        self.assertEqual(git(self.root, "status", "--porcelain"), "")
        self.assertEqual(git(self.root, "show", "--name-only", "--format=", "HEAD"), "password.py")

    def test_only_the_move_to_done_commits(self):
        self.create()
        result, _ = self.move("T1", "dev", "review", "real-testing")
        self.assertNotIn("commit", result)
        self.assertEqual(self.subjects(), ["initial"])

    def test_refuses_done_when_the_commit_fails(self):
        self.create(tasks=ALONE)
        self.move("T1", "dev", "review", "real-testing")
        (self.root / "password.py").write_text("def check(): ...\n")
        self.refuse_every_commit()
        self.refused("lint failed", self.move, "T1", "done")
        task = self.stored()["tasks"][0]
        self.assertEqual((task["status"], "real_testing" in task), ("real-testing", False))
        self.assertEqual(self.subjects(), ["initial"])

    def test_done_with_nothing_to_commit_gives_no_commit(self):
        self.create(tasks=ALONE)
        result, _ = self.finish("T1")
        self.assertEqual((result["status"], result["commit"]), ("done", ""))
        self.assertEqual((self.subjects(), self.stored()["tasks"][0]["status"]), (["initial"], "done"))

    def test_done_outside_git_gives_no_commit(self):
        outside = tempfile.TemporaryDirectory()
        self.addCleanup(outside.cleanup)
        self.root = Path(outside.name)
        self.create()
        self.assertEqual(self.finish("T1")[0]["commit"], "")

    def test_a_folder_inside_a_git_repository_is_not_committed(self):
        self.root = self.root / "sub" / "project"
        self.root.mkdir(parents=True)
        self.create()
        self.assertEqual(self.finish("T1")[0]["commit"], "")
        self.assertEqual((self.subjects(), git(self.root, "symbolic-ref", "--short", "HEAD")), (["initial"], "main"))

    def test_done_from_review_commits_the_work_of_a_task_with_no_real_test(self):
        self.create(tasks=ALONE, real_test=False)
        self.move("T1", "dev")
        (self.root / "login.py").write_text("def login(): pass\n")
        self.move("T1", "review")
        result, _ = self.move("T1", "done", note=REVIEW)
        self.assertEqual(self.subjects(), ["login T1: Reject an empty password", "initial"])
        self.assertEqual(result["commit"], git(self.root, "rev-parse", "--short", "HEAD"))
        self.assertEqual(git(self.root, "status", "--porcelain"), "")

    def test_a_direct_close_commits_the_work_of_the_task_as_done_does(self):
        self.create(tasks=ALONE)
        self.move("T1", "dev")
        (self.root / "password.py").write_text("def check(): ...\n")
        result, _ = self.close("T1")
        self.assertEqual(self.subjects(), ["login T1: Reject an empty password", "initial"])
        self.assertEqual(result["commit"], git(self.root, "rev-parse", "--short", "HEAD"))
        self.assertEqual(git(self.root, "show", "--name-only", "--format=", "HEAD"), "password.py")
        self.refuse_every_commit()
        self.move("T2", "dev")
        (self.root / "hash.py").write_text("def hash(): ...\n")
        self.refused("lint failed", self.close, "T2")
        task = self.stored()["tasks"][1]
        self.assertEqual((task["status"], "closed" in task), ("dev", False))


class BuildFolderTest(GitBase):
    """No commit of the tool takes a build folder, and no file of the project changes for that."""

    def write(self, *names):
        for name in names:
            (self.root / name).parent.mkdir(parents=True, exist_ok=True)
            (self.root / name).write_text("x\n")

    def done(self, *names):
        """Develop T1 in the project root: write the files, then finish the task. Return the files of the commit."""
        self.create(tasks=ALONE)
        self.move("T1", "dev")
        self.write(*names)
        self.move("T1", "review", "real-testing", "done")
        return git(self.root, "show", "--name-only", "--format=", "HEAD").splitlines()

    def test_done_leaves_the_build_folders_out_of_the_commit(self):
        files = self.done("src/password.py", "build/app.o", "cmake-build-debug/Makefile", "out/app", "dist/app.tar",
                          "target/debug/app", "node_modules/left-pad/index.js", "src/__pycache__/password.pyc",
                          ".venv/bin/python", "venv/bin/python", "sub/project/build/lib.a")
        self.assertEqual(files, ["src/password.py"])
        self.assertEqual(git(self.root, "status", "--porcelain"), "")

    def test_a_folder_that_holds_a_cmake_cache_is_a_build_folder(self):
        files = self.done("main.c", "bld arm/CMakeCache.txt", "bld arm/obj/main.o", "tools/[x86]/CMakeCache.txt",
                          "tools/[x86]/main.o", "tools/run.sh")
        self.assertEqual(files, ["main.c", "tools/run.sh"])
        self.assertEqual(git(self.root, "status", "--porcelain"), "")

    def test_a_folder_that_holds_a_tracked_file_is_not_a_build_folder(self):
        self.write("dist/tool.py", "docs/build/index.md", "gen/CMakeCache.txt")
        git(self.root, "add", "--all")
        git(self.root, "commit", "--quiet", "--message", "folders of the project")
        files = self.done("dist/new.py", "docs/build/new.md", "gen/new.txt", "build/app.o", "CMakeCache.txt", "main.c")
        self.assertEqual(files, ["CMakeCache.txt", "dist/new.py", "docs/build/new.md", "gen/new.txt", "main.c"])

    def test_what_the_project_ignores_stays_out_and_its_gitignore_does_not_change(self):
        (self.root / ".gitignore").write_text("*.log\n")
        git(self.root, "add", "--all")
        git(self.root, "commit", "--quiet", "--message", "ignore the logs")
        self.assertEqual(self.done("app.py", "debug.log", "build/app.o"), ["app.py"])
        self.assertEqual((self.root / ".gitignore").read_text(), "*.log\n")

    def test_git_ignores_the_build_folders_in_this_clone_only_and_each_one_once(self):
        exclude = self.root / ".git" / "info" / "exclude"
        exclude.parent.mkdir(exist_ok=True)
        exclude.write_text("*.tmp")  # A file of the human partner, with no end of line.
        self.create(tasks=ALONE)
        self.move("T1", "dev")
        self.write("build/app.o")
        self.assertEqual(git(self.root, "status", "--porcelain"), "")
        self.move("T1", "review", "real-testing", "done")
        self.finish("T2")
        lines = exclude.read_text().splitlines()
        self.assertEqual((lines[0], lines.count("build/"), lines.count("cmake-build-*/")), ("*.tmp", 1, 1))


class WorktreeTest(GitBase):
    """T1 and T2 can start together: each one is developed in its own git worktree, then merged in the root."""

    def setUp(self):
        super().setUp()
        (self.root / "app.txt").write_text("base\n")
        git(self.root, "add", "--all")
        git(self.root, "commit", "--quiet", "--message", "base")
        self.create()

    def develop(self, task_id, name, text):
        """Start a task and write one file in its worktree. Return the worktree."""
        tree = self.root / self.move(task_id, "dev")[0]["worktree"]
        (tree / name).write_text(text)
        return tree

    def merge_then_fail(self, task_id):
        """Ask done for a task: its worktree is merged, then the tests fail in the root. Return its commit."""
        self.move(task_id, "review", "real-testing")
        with patch.object(progress, "run_tests", side_effect=[PASS, FAIL]):
            self.refused("failed (exit 1)", progress.update, self.root, "login", task_id, "done", REAL_TEST)
        return git(self.root, "rev-parse", "--short", "HEAD")

    def test_dev_gives_a_worktree_to_each_task_that_can_run_with_another(self):
        first, second = self.move("T1", "dev")[0], self.move("T2", "dev")[0]
        self.assertEqual((first["worktree"], second["worktree"]), (".worktrees/login/T1", ".worktrees/login/T2"))
        self.assertEqual(git(self.root / first["worktree"], "branch", "--show-current"), "tdd/login/T1")
        self.assertEqual((self.root / second["worktree"] / "app.txt").read_text(), "base\n")
        self.assertEqual(self.stored()["tasks"][0]["worktree"], ".worktrees/login/T1")
        self.assertEqual(progress.next_tasks(self.root, "login")["dev"][1]["worktree"], ".worktrees/login/T2")
        self.assertEqual(git(self.root, "status", "--porcelain"), "")

    def test_the_worktree_of_a_task_holds_the_work_of_the_tasks_it_depends_on(self):
        self.create(tasks=[TASKS[0], TASKS[1], {"id": "T3", "title": "Lock after 3 failures", "depends_on": ["T1"]}])
        self.develop("T1", "one.txt", "1\n")
        self.develop("T2", "two.txt", "2\n")
        self.refused("not done: T1", self.move, "T3", "dev")
        self.move("T1", "review", "real-testing", "done")
        tree = self.develop("T3", "three.txt", "3\n")
        self.assertEqual(((tree / "one.txt").read_text(), (tree / "two.txt").exists()), ("1\n", False))

    def test_the_worktree_of_a_task_holds_the_work_of_a_dependency_developed_in_the_root(self):
        self.create(tasks=[TASKS[0], {**TASKS[1], "depends_on": ["T1"]}, {**TASKS[2], "depends_on": ["T1"]}])
        self.assertNotIn("worktree", self.move("T1", "dev")[0])
        (self.root / "one.txt").write_text("1\n")
        self.move("T1", "review", "real-testing", "done")
        trees = [self.develop("T2", "two.txt", "2\n"), self.develop("T3", "three.txt", "3\n")]
        self.assertEqual([(tree / "one.txt").read_text() for tree in trees], ["1\n", "1\n"])

    def test_dev_keeps_a_task_that_runs_alone_in_the_root(self):
        self.create(tasks=[TASKS[0], {"id": "T2", "title": "Hash the password", "depends_on": ["T1"]}])
        result, _ = self.move("T1", "dev")
        self.assertEqual({"worktree", "no_worktree"} & result.keys(), set())
        self.assertFalse((self.root / ".worktrees").exists())

    def test_dev_says_why_a_task_gets_no_worktree(self):
        (self.root / "notes.txt").write_text("not committed\n")
        result, _ = self.move("T1", "dev")
        self.assertIn("uncommitted changes: notes.txt", result["no_worktree"])
        self.assertEqual((result["status"], "worktree" in result), ("dev", False))
        shutil.rmtree(self.root / ".git")
        git(self.root, "init", "--quiet")
        self.create(feature="signup")
        self.assertIn("no commit", self.move("T1", "dev", feature="signup")[0]["no_worktree"])
        shutil.rmtree(self.root / ".git")
        self.assertIn("not the top folder of a git repository",
                      self.move("T2", "dev", feature="signup")[0]["no_worktree"])

    def test_a_build_folder_in_the_root_does_not_stop_the_worktrees(self):
        (self.root / "build").mkdir()
        (self.root / "build" / "app.o").write_text("x\n")
        result, _ = self.move("T1", "dev")
        self.assertEqual((result.get("worktree"), "no_worktree" in result), (".worktrees/login/T1", False))

    def test_done_leaves_the_build_folders_of_the_worktree_and_of_the_root_out_of_the_commit(self):
        tree = self.develop("T1", "one.txt", "1\n")
        self.develop("T2", "two.txt", "2\n")
        for name in ("build/app.o", "bld/CMakeCache.txt", "bld/app.o"):
            (tree / name).parent.mkdir(exist_ok=True)
            (tree / name).write_text("x\n")
        (self.root / "build").mkdir()
        (self.root / "build" / "app.o").write_text("x\n")
        self.move("T1", "review", "real-testing", "done")
        self.assertEqual(git(self.root, "show", "--name-only", "--format=", "HEAD"), "one.txt")

    def test_done_merges_the_worktree_in_the_one_commit_of_the_task(self):
        first, second = self.develop("T1", "one.txt", "1\n"), self.develop("T2", "two.txt", "2\n")
        result, run = self.move("T1", "review", "real-testing", "done")
        self.assertEqual([call.args[1] for call in run.call_args_list], [first, self.root])
        self.assertEqual((result["status"], "worktree" in result, first.exists()), ("done", False, False))
        self.assertNotIn("worktree", self.stored()["tasks"][0])
        self.assertEqual(result["commit"], git(self.root, "rev-parse", "--short", "HEAD"))
        self.assertEqual(git(self.root, "show", "--name-only", "--format=", "HEAD"), "one.txt")
        self.move("T2", "review", "real-testing", "done")
        self.assertEqual(self.subjects(), ["login T2: Hash the password", "login T1: Reject an empty password",
                                           "base", "initial"])
        self.assertEqual((git(self.root, "status", "--porcelain"), git(self.root, "branch", "--show-current")),
                         ("", "feature/login"))
        self.assertEqual(sorted(path.name for path in self.root.glob("*.txt")), ["app.txt", "one.txt", "two.txt"])
        self.assertEqual((git(self.root, "branch", "--list", "tdd/*"), second.exists()), ("", False))
        self.assertFalse((self.root / ".worktrees").exists())

    def test_done_from_review_merges_the_worktree_of_a_task_with_no_real_test(self):
        progress.set_real_test(self.root, "login", False)
        first = self.develop("T1", "one.txt", "1\n")
        self.develop("T2", "two.txt", "2\n")
        self.move("T1", "review")
        result, run = self.move("T1", "done", note=REVIEW)
        self.assertEqual([call.args[1] for call in run.call_args_list], [first, self.root])
        self.assertEqual((result["status"], "worktree" in result, first.exists()), ("done", False, False))
        self.assertEqual(self.subjects()[0], "login T1: Reject an empty password")
        self.assertEqual(git(self.root, "show", "--name-only", "--format=", "HEAD"), "one.txt")

    def test_done_sends_a_merge_conflict_back_to_dev_with_the_conflict_as_note(self):
        self.develop("T1", "app.txt", "one\n")
        tree = self.develop("T2", "app.txt", "two\n")
        self.move("T1", "review", "real-testing", "done")
        head = git(self.root, "rev-parse", "HEAD")
        result, run = self.move("T2", "review", "real-testing", "done")
        self.assertEqual((result["status"], result["rejections"]), ("dev", 1))
        self.assertNotIn("escalate", result)
        self.assertEqual([entry["status"] for entry in self.stored()["tasks"][1]["history"]],
                         ["dev", "review", "real-testing", "dev"])
        self.assertEqual(result["note"], "app.txt: merge conflict with the last commit of the project root -> in the "
                         f"worktree .worktrees/login/T2, run `git merge {head}`, keep the work of both sides and make "
                         "the tests pass")
        stored = self.stored()["tasks"][1]
        self.assertEqual((stored["status"], stored["note"]), ("dev", result["note"]))
        self.assertEqual((git(self.root, "rev-parse", "HEAD"), git(tree, "status", "--porcelain")), (head, ""))
        run.assert_not_called()
        subprocess.run(["git", "merge", head], cwd=tree, capture_output=True)
        (tree / "app.txt").write_text("one and two\n")
        self.assertEqual(self.move("T2", "review", "real-testing", "done")[0]["status"], "done")
        self.assertEqual((self.root / "app.txt").read_text(), "one and two\n")
        self.assertEqual(git(self.root, "status", "--porcelain"), "")

    def test_done_runs_the_tests_in_the_worktree_before_the_root_changes(self):
        tree = self.develop("T1", "one.txt", "1\n")
        self.move("T1", "review", "real-testing")
        self.refused("failed in the worktree .worktrees/login/T1", self.move, "T1", "done", tests=FAIL)
        self.refused("test_lock ... FAILED", self.move, "T1", "done", tests=FAIL)
        self.assertEqual((self.subjects()[0], tree.exists()), ("base", True))
        self.assertEqual(self.stored()["tasks"][0]["status"], "real-testing")

    def test_done_can_be_asked_again_when_the_tests_fail_in_the_root_after_the_merge(self):
        self.develop("T1", "one.txt", "1\n")
        self.merge_then_fail("T1")
        self.assertEqual((self.root / "one.txt").read_text(), "1\n")
        self.assertEqual(self.move("T1", "done")[0]["status"], "done")
        self.assertEqual(self.subjects()[:2], ["login T1: Reject an empty password", "base"])

    def test_done_can_be_asked_again_after_another_task_was_merged_on_top_of_the_failed_one(self):
        self.create(tasks=[{"id": "T4", "title": "Reject an empty password"},
                           {"id": "T8", "title": "Hash the password"}])
        tree = self.develop("T4", "four.txt", "4\n")
        self.develop("T8", "eight.txt", "8\n")
        merged = self.merge_then_fail("T4")
        self.move("T8", "review", "real-testing", "done")
        head = git(self.root, "rev-parse", "HEAD")
        result, run = self.move("T4", "done")
        self.assertEqual([call.args[1] for call in run.call_args_list], [self.root])
        self.assertEqual((result["status"], result["commit"], "worktree" in result), ("done", merged, False))
        self.assertEqual(git(self.root, "rev-parse", "HEAD"), head)
        self.assertEqual(self.subjects()[:3], ["login T8: Hash the password", "login T4: Reject an empty password",
                                               "base"])
        self.assertEqual((self.stored()["tasks"][0]["status"], tree.exists()), ("done", False))
        self.assertEqual((git(self.root, "branch", "--list", "tdd/*"), git(self.root, "status", "--porcelain")),
                         ("", ""))

    def test_done_can_be_asked_again_in_a_worktree_that_already_merged_the_task_put_on_top(self):
        tree = self.develop("T1", "one.txt", "1\n")
        self.develop("T2", "two.txt", "2\n")
        merged = self.merge_then_fail("T1")
        self.move("T2", "review", "real-testing", "done")
        head = git(self.root, "rev-parse", "HEAD")
        git(tree, "merge", "--quiet", "--no-edit", head)  # What a refused done left in the worktree.
        result, run = self.move("T1", "done")
        self.assertEqual([call.args[1] for call in run.call_args_list], [self.root])
        self.assertEqual((result["status"], result["commit"], tree.exists()), ("done", merged, False))
        self.assertEqual(git(self.root, "rev-parse", "HEAD"), head)

    def test_done_asked_again_merges_nothing_when_the_task_on_top_changed_the_same_lines(self):
        first = self.develop("T1", "app.txt", "one\n")
        git(first, "commit", "--quiet", "--all", "--message", "a commit of the developer")
        tree = self.develop("T2", "app.txt", "two\n")
        merged = self.merge_then_fail("T1")
        self.assertEqual(self.move("T2", "review", "real-testing", "done")[0]["status"], "dev")
        subprocess.run(["git", "merge", merged], cwd=tree, capture_output=True)
        (tree / "app.txt").write_text("one and two\n")
        self.move("T2", "review", "real-testing", "done")
        result, _ = self.move("T1", "done")
        self.assertEqual((result["status"], result["commit"], result["rejections"]), ("done", merged, 0))
        self.assertEqual((self.root / "app.txt").read_text(), "one and two\n")
        self.assertEqual(self.subjects()[:3], ["login T2: Hash the password", "login T1: Reject an empty password",
                                               "base"])

    def test_done_can_be_asked_again_when_the_commit_fails_in_the_root_after_the_merge(self):
        tree = self.develop("T1", "one.txt", "1\n")
        self.move("T1", "review", "real-testing")
        (self.root / "notes.txt").write_text("written in the root while the task was in its worktree\n")
        self.refuse_every_commit()
        self.refused("lint failed", self.move, "T1", "done")
        self.assertEqual((self.stored()["tasks"][0]["status"], tree.exists()), ("real-testing", True))
        (self.root / ".git" / "hooks" / "pre-commit").unlink()
        self.assertEqual(self.move("T1", "done")[0]["status"], "done")
        self.assertEqual(self.subjects()[:2], ["login T1: Reject an empty password", "base"])

    def test_done_refuses_a_merge_that_git_cannot_start(self):
        tree = self.develop("T1", "one.txt", "1\n")
        self.move("T1", "review", "real-testing")
        git(tree, "checkout", "--quiet", "--orphan", "other")
        git(tree, "commit", "--quiet", "-m", "no common history")
        self.refused("unrelated histories", self.move, "T1", "done")
        self.assertEqual(self.subjects()[0], "base")

    def test_dev_refuses_a_task_with_no_worktree_while_another_task_has_one(self):
        self.move("T1", "dev")
        (self.root / "notes.txt").write_text("not committed\n")
        self.refused("stays new: it gets no worktree (uncommitted changes: notes.txt",
                     self.move, "T2", "dev")
        self.assertEqual(self.stored()["tasks"][1]["status"], "new")

    def test_done_takes_a_folder_named_specs_of_the_project_as_any_other_folder(self):
        tree = self.develop("T1", "one.txt", "1\n")
        (tree / "specs").mkdir()
        (tree / "specs" / "api.md").write_text("a file of the project\n")
        self.move("T1", "review", "real-testing", "done")
        self.assertEqual(git(self.root, "show", "--name-only", "--format=", "HEAD"), "one.txt\nspecs/api.md")
        self.assertEqual(git(self.root, "status", "--porcelain"), "")

    def test_done_refuses_a_worktree_that_holds_no_change(self):
        self.move("T1", "dev", "review", "real-testing")
        self.refused("holds no change", self.move, "T1", "done")
        self.assertEqual(self.stored()["tasks"][0]["status"], "real-testing")

    def test_a_direct_close_merges_the_worktree_in_the_one_commit_of_the_task(self):
        first = self.develop("T1", "one.txt", "1\n")
        self.develop("T2", "two.txt", "2\n")
        result, run = self.close("T1")
        self.assertEqual([call.args[1] for call in run.call_args_list], [first, self.root])
        self.assertEqual((result["status"], "worktree" in result, first.exists()), ("done", False, False))
        self.assertEqual(result["commit"], git(self.root, "rev-parse", "--short", "HEAD"))
        self.assertEqual(self.subjects()[:2], ["login T1: Reject an empty password", "base"])
        self.assertEqual(git(self.root, "show", "--name-only", "--format=", "HEAD"), "one.txt")
        self.assertEqual((self.stored()["tasks"][0]["closed"], git(self.root, "branch", "--list", "tdd/login/T1")),
                         (CLOSED, ""))

    def test_a_direct_close_sends_a_merge_conflict_back_to_dev_as_done_does(self):
        self.develop("T1", "app.txt", "one\n")
        tree = self.develop("T2", "app.txt", "two\n")
        self.close("T1")
        head = git(self.root, "rev-parse", "HEAD")
        result, run = self.close("T2")
        self.assertEqual((result["status"], result["rejections"]), ("dev", 1))
        self.assertIn("app.txt: merge conflict", result["note"])
        self.assertNotIn("closed", self.stored()["tasks"][1])
        self.assertEqual(git(self.root, "rev-parse", "HEAD"), head)
        run.assert_not_called()
        subprocess.run(["git", "merge", head], cwd=tree, capture_output=True)
        (tree / "app.txt").write_text("one and two\n")
        self.assertEqual(self.close("T2")[0]["status"], "done")
        self.assertEqual((self.root / "app.txt").read_text(), "one and two\n")

    def test_a_direct_close_takes_a_worktree_that_holds_no_change_and_makes_no_commit(self):
        tree = self.root / self.move("T1", "dev")[0]["worktree"]
        self.move("T2", "dev")
        head = git(self.root, "rev-parse", "HEAD")
        result, _ = self.close("T1")
        self.assertEqual((result["status"], result["commit"], tree.exists()), ("done", "", False))
        self.assertEqual((git(self.root, "rev-parse", "HEAD"), self.subjects()[0]), (head, "base"))
        self.assertEqual(git(self.root, "branch", "--list", "tdd/login/T1"), "")
        self.assertNotIn("worktree", self.stored()["tasks"][0])

    def test_refuses_to_run_from_inside_a_worktree(self):
        tree = self.develop("T1", "one.txt", "1\n")
        self.refused("from the project root", progress.next_tasks, tree, "login")
        self.refused("from the project root", progress.update, tree, "login", "T1", "review")


class ProjectTest(Base):
    """`~/specs` holds the features of every project: one folder per project, named after the folder of its root."""

    def other(self, name):
        """Another project root, in its own parent folder."""
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name) / name
        root.mkdir()
        return root

    def test_each_project_has_its_own_folder_and_sees_only_its_features(self):
        shop = self.other("shop")
        self.create()
        progress.create(shop, "cart", "run-tests", TASKS[:1])
        self.assertTrue((self.home / "specs" / "shop" / "cart" / "progress.json").is_file())
        self.assertEqual([s["feature"] for s in progress.status(self.root)], ["login"])
        self.assertEqual([s["feature"] for s in progress.status(shop)], ["cart"])
        self.refused("no progress file", progress.next_tasks, shop, "login")

    def test_a_project_with_the_same_folder_name_does_not_touch_the_features_of_the_other(self):
        twin = self.other(self.root.name)
        self.create()
        self.move("T1", "dev")
        self.assertEqual((progress.status(twin), progress.verify(twin)), ([], []))
        for call in (progress.next_tasks, progress.summary, progress.status):
            self.refused(f"is a feature of the project {self.root.resolve()}", call, twin, "login")
        self.refused("Use another feature name", progress.create, twin, "login", "run-tests", TASKS[:1])
        progress.create(twin, "signup", "run-tests", TASKS[:1])
        self.assertEqual([s["feature"] for s in progress.status(twin)], ["signup"])
        self.assertEqual([s["feature"] for s in progress.status(self.root)], ["login"])

    def test_a_project_that_moved_keeps_its_features(self):
        self.create()
        self.move("T1", "dev")
        moved = self.other(self.root.name)
        shutil.rmtree(self.root)
        self.assertEqual([s["feature"] for s in progress.status(moved)], ["login"])
        progress.update(moved, "login", "T1", "review")
        self.root = moved
        self.assertEqual((self.stored()["root"], self.stored()["tasks"][0]["status"]), (str(moved.resolve()), "review"))


class StatusTest(Base):
    def test_counts_and_remaining(self):
        self.create()
        self.finish("T1")
        self.move("T2", "dev", "review", "dev", note="No test for the empty string.")
        result = progress.status(self.root, "login")
        self.assertEqual(result["counts"], {"new": 1, "dev": 1, "review": 0, "real-testing": 0, "done": 1})
        self.assertEqual((result["remaining"], result["finished"], result["status"]), (["T2", "T3"], False, "open"))
        self.assertEqual(result["tasks"], {"T1": "done", "T2": "dev", "T3": "new"})
        self.assertEqual(result["rejections"], {"T1": 0, "T2": 1, "T3": 0})

    def test_lists_every_feature(self):
        self.create()
        self.create(feature="signup", tasks=TASKS[:1])
        self.assertEqual([s["feature"] for s in progress.status(self.root)], ["login", "signup"])


class DashboardTest(Base):
    def test_shows_every_feature_and_task_with_status_and_rejections(self):
        self.create()
        self.create(feature="signup", tasks=TASKS[:1])
        self.finish("T1")
        self.move("T2", "dev", "review", "dev", note="No test for the empty string.")
        self.assertEqual(progress.dashboard(self.root).splitlines(), [
            "login (open): 1 of 3 tasks done",
            "  TASK  STATUS  REJECTIONS  TITLE",
            "  T1    done    0           Reject an empty password",
            "  T2    dev     1           Hash the password",
            "  T3    new     0           Lock after 3 failures",
            "",
            "signup (open): 0 of 1 tasks done",
            "  TASK  STATUS  REJECTIONS  TITLE",
            "  T1    new     0           Reject an empty password",
        ])

    def test_shows_one_feature_and_a_task_rejected_3_times_as_any_task(self):
        self.create()
        self.create(feature="signup", tasks=TASKS[:1])
        self.move("T1", "dev", "review", "dev", "review", "dev", "review", "dev", note="Wrong.")
        lines = progress.dashboard(self.root, "login").splitlines()
        self.assertEqual(lines[:3], [
            "login (open): 0 of 3 tasks done",
            "  TASK  STATUS  REJECTIONS  TITLE",
            "  T1    dev     3           Reject an empty password",
        ])
        self.assertEqual(len(lines), 5)

    def test_says_when_there_is_no_feature_and_refuses_an_unknown_one(self):
        self.assertEqual(progress.dashboard(self.root), f"No feature: {self.specs} holds no progress.json.")
        self.refused("no progress file", progress.dashboard, self.root, "login")


class VerifyTest(Base):
    def verify(self, tests=PASS):
        with patch.object(progress, "run_tests", return_value=tests) as run:
            return progress.verify(self.root), run

    def test_ignores_missing_and_not_started_features(self):
        self.assertEqual(self.verify()[0], [])
        self.create()
        lines, run = self.verify()
        self.assertEqual(lines, [])
        run.assert_not_called()

    def test_names_unfinished_tasks_without_running_the_tests(self):
        self.create()
        self.move("T1", "dev")
        lines, run = self.verify()
        self.assertEqual(lines[0], "FAIL: login: task T1 is 'dev', not 'done'")
        self.assertEqual(len(lines), 3)
        run.assert_not_called()

    def test_a_task_rejected_3_times_is_unfinished_as_any_task(self):
        self.create()
        self.move("T1", "dev", "review", "dev", "review", "dev", "review", "dev", note="Wrong.")
        self.assertEqual(self.verify()[0][0], "FAIL: login: task T1 is 'dev', not 'done'")

    def test_closes_the_feature_when_all_done_and_tests_pass(self):
        self.create(tasks=TASKS[:1])
        self.finish("T1")
        self.assertEqual(self.verify()[0], [])
        self.assertEqual(self.stored()["status"], "closed")
        self.verify()[1].assert_not_called()
        self.refused("closed", self.create, tasks=TASKS[:1])

    def test_reports_failing_tests_and_keeps_the_feature_open(self):
        self.create(tasks=TASKS[:1])
        self.finish("T1")
        lines, _ = self.verify(tests=FAIL)
        self.assertEqual(lines[0], "FAIL: login: test command failed: run-tests")
        self.assertIn("test_lock ... FAILED", lines[1])
        self.assertEqual(self.stored()["status"], "open")


class CloseTest(GitBase, VerifyTest):
    def test_closing_commits_nothing(self):
        self.create(tasks=TASKS[:1])
        self.finish("T1")
        (self.root / "notes.txt").write_text("not for a commit\n")
        (self.specs / "login" / "summary.md").write_text("# Summary: login\n")
        self.assertEqual(self.verify()[0], [])
        self.assertEqual((self.stored()["status"], self.subjects()), ("closed", ["initial"]))
        self.assertEqual(git(self.root, "status", "--porcelain"), "?? notes.txt")


class PullRequestTest(GitBase):
    URL = "https://github.com/owner/project/pull/7"

    def pull_request(self, tests=PASS, opened=(0, URL)):
        with patch.object(progress, "run_tests", return_value=tests), \
                patch.object(progress, "open_pull_request", return_value=opened) as opener:
            return progress.pull_request(self.root, "login"), opener

    def develop(self, *task_ids):
        """Finish each task with one file of work, so that it has a commit."""
        for task_id in task_ids:
            self.move(task_id, "dev")
            (self.root / f"{task_id}.txt").write_text("work\n")
            self.move(task_id, "review", "real-testing", "done")

    def test_closes_the_feature_pushes_the_branch_and_opens_the_pull_request(self):
        self.create(tasks=ALONE)
        self.develop("T1", "T2")
        result, opener = self.pull_request()
        self.assertEqual(result, {"feature": "login", "branch": "feature/login", "url": self.URL})
        self.assertEqual(self.stored()["status"], "closed")
        self.assertEqual(self.subjects("feature/login", self.remote), [
            "login T2: Hash the password", "login T1: Reject an empty password", "initial"])
        self.assertEqual(self.subjects("main", self.remote), ["initial"])
        (root, branch, title, body), _ = opener.call_args
        self.assertEqual((root, branch, title), (self.root, "feature/login", "login"))
        for text in ("- T1: Reject an empty password", "- T2: Hash the password", "run-tests"):
            self.assertIn(text, body)

    def test_the_pull_request_shows_the_spec_and_the_summary_that_are_not_in_the_branch(self):
        self.create(tasks=TASKS[:1])
        self.develop("T1")
        _, opener = self.pull_request()
        self.assertTrue(opener.call_args.args[3].endswith("Test command: `run-tests`"))
        git(self.root, "push", "--quiet", "origin", "--delete", "feature/login")
        (self.specs / "login" / "spec.md").write_text("# Spec: login\n\n## Goal\nA user logs in.\n")
        (self.specs / "login" / "summary.md").write_text("# Summary: login\n\n## Time and attempts\n| T1 |\n")
        _, opener = self.pull_request()
        self.assertTrue(opener.call_args.args[3].endswith(
            "Test command: `run-tests`\n\n# Spec: login\n\n## Goal\nA user logs in.\n\n"
            "# Summary: login\n\n## Time and attempts\n| T1 |"))
        self.assertEqual(git(self.root, "show", "--name-only", "--format=", "origin/feature/login"), "T1.txt")

    def test_refuses_an_unfinished_feature_and_pushes_nothing(self):
        self.create(tasks=ALONE)
        self.finish("T1")
        self.refused("login: task T2 is 'new', not 'done'", self.pull_request)
        self.finish("T2")
        self.refused("login: test command failed: run-tests\n  test_lock ... FAILED", self.pull_request, tests=FAIL)
        self.assertEqual((self.stored()["status"], git(self.remote, "branch", "--list", "feature/*")), ("open", ""))

    def test_refuses_to_push_the_default_branch_of_the_remote(self):
        git(self.root, "checkout", "--quiet", "-b", "work")
        git(self.root, "push", "--quiet", "origin", "work")
        git(self.remote, "symbolic-ref", "HEAD", "refs/heads/work")
        self.create(tasks=TASKS[:1])
        self.finish("T1")
        self.refused("default branch 'work'", self.pull_request)
        self.assertEqual(self.subjects("work", self.remote), ["initial"])

    def test_refuses_without_a_remote_and_still_closes_the_feature(self):
        git(self.root, "remote", "remove", "origin")
        self.create(tasks=TASKS[:1])
        self.finish("T1")
        self.refused("no pull request: the remote 'origin'", self.pull_request)
        self.assertEqual((self.stored()["status"], self.subjects()), ("closed", ["initial"]))

    def test_says_that_the_branch_is_pushed_when_the_pull_request_cannot_be_opened(self):
        self.create(tasks=TASKS[:1])
        self.develop("T1")
        self.refused("the branch 'feature/login' is pushed, but the pull request is not open: gh: not found",
                     self.pull_request, opened=(1, "gh: not found"))
        self.assertEqual(self.subjects("feature/login", self.remote)[0], "login T1: Reject an empty password")

    def test_refuses_outside_git(self):
        outside = tempfile.TemporaryDirectory()
        self.addCleanup(outside.cleanup)
        self.root = Path(outside.name)
        self.create(tasks=TASKS[:1])
        self.finish("T1")
        self.refused("not on a branch of a git repository", self.pull_request)

    def test_opens_the_pull_request_with_the_github_command_line(self):
        tools = self.root / "tools"
        tools.mkdir()
        (tools / "gh").write_text(f'#!/bin/sh\necho "$@" > called.txt\necho "{self.URL}"\n')
        (tools / "gh").chmod(0o755)
        with patch.dict(os.environ, {"PATH": f"{tools}{os.pathsep}{os.environ['PATH']}"}):
            result = progress.open_pull_request(self.root, "feature/login", "login", "the body")
        self.assertEqual(result, (0, self.URL))
        self.assertEqual((self.root / "called.txt").read_text().strip(),
                         "pr create --head feature/login --title login --body the body")


class CommandLineTest(Base):
    def run_cli(self, *args, stdin=""):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err), patch("sys.stdin", io.StringIO(stdin)):
            code = progress.main(["--root", str(self.root), *args])
        return code, out.getvalue(), err.getvalue()

    def test_create_update_next_status(self):
        code, out, _ = self.run_cli("create", "login", "--test-command", "true", stdin=json.dumps(TASKS))
        self.assertEqual((code, json.loads(out)["status"]), (0, "open"))
        code, out, _ = self.run_cli("update", "login", "T1", "dev")
        self.assertEqual((code, json.loads(out)["status"]), (0, "dev"))
        code, out, _ = self.run_cli("next", "login")
        self.assertEqual([t["id"] for t in json.loads(out)["ready"]], ["T2"])
        code, out, _ = self.run_cli("status", "login", "--json")
        self.assertEqual(json.loads(out)["remaining"], ["T1", "T2", "T3"])

    def test_status_prints_the_dashboard(self):
        self.run_cli("create", "login", "--test-command", "true", stdin=json.dumps(TASKS[:1]))
        for arguments in (("status",), ("status", "login")):
            code, out, _ = self.run_cli(*arguments)
            self.assertEqual((code, out), (0, "login (open): 0 of 1 tasks done\n"
                                              "  TASK  STATUS  REJECTIONS  TITLE\n"
                                              "  T1    new     0           Reject an empty password\n"))
        code, out, _ = self.run_cli("status", "--json")
        self.assertEqual((code, json.loads(out)[0]["rejections"]), (0, {"T1": 0}))

    def test_pr_prints_the_pull_request_or_the_refusal(self):
        self.run_cli("create", "login", "--test-command", "true", stdin=json.dumps(TASKS[:1]))
        code, out, err = self.run_cli("pr", "login")
        self.assertEqual((code, out, err), (1, "", "ERROR: login: task T1 is 'new', not 'done'\n"))
        with patch.object(progress, "pull_request", return_value={"url": "https://example.com/pull/1"}) as opener:
            code, out, _ = self.run_cli("pr", "login")
        self.assertEqual((code, json.loads(out)["url"]), (0, "https://example.com/pull/1"))
        opener.assert_called_once_with(str(self.root), "login")

    def test_comments_and_summary(self):
        self.run_cli("create", "login", "--test-command", "true", stdin=json.dumps(TASKS[:1]))
        code, out, _ = self.run_cli("review-comment", "login", "T1", REJECTED)
        self.assertEqual((code, json.loads(out)["comment"]), (0, REJECTED))
        code, out, _ = self.run_cli("user-comment", "login", "T1", FAILED)
        self.assertEqual((code, json.loads(out)["comment"]), (0, FAILED))
        code, out, _ = self.run_cli("summary", "login")
        task = json.loads(out)["tasks"][0]
        self.assertEqual((code, task["review_comments"][0]["comment"], task["user_comments"][0]["comment"]),
                         (0, REJECTED, FAILED))
        code, _, err = self.run_cli("user-comment", "login", "T1", " ")
        self.assertEqual((code, err), (1, "ERROR: a comment cannot be empty\n"))

    def test_close_task(self):
        self.run_cli("create", "login", "--test-command", "true", stdin=json.dumps(TASKS[:1]))
        self.run_cli("update", "login", "T1", "dev")
        code, _, err = self.run_cli("close-task", "login", "T1", " ")
        self.assertEqual((code, err.startswith("ERROR: a task closed directly needs a note")), (1, True))
        code, out, _ = self.run_cli("close-task", "login", "T1", CLOSED)
        self.assertEqual((code, json.loads(out)["status"], json.loads(out)["closed"]), (0, "done", CLOSED))
        code, _, err = self.run_cli("close-task", "login", "T1", CLOSED)
        self.assertEqual((code, err), (1, "ERROR: task 'T1' is already done\n"))

    def test_no_real_test(self):
        code, out, _ = self.run_cli("create", "login", "--test-command", "true", "--no-real-test",
                                    stdin=json.dumps(TASKS[:2]))
        self.assertEqual((code, json.loads(out)["real_test"]), (0, False))
        code, out, _ = self.run_cli("next", "login")
        self.assertEqual((code, json.loads(out)["real_test"]), (0, False))
        self.run_cli("update", "login", "T1", "dev")
        self.run_cli("update", "login", "T1", "review")
        code, out, _ = self.run_cli("update", "login", "T1", "done", "--note", REVIEW)
        self.assertEqual((code, json.loads(out)["status"]), (0, "done"))
        code, out, _ = self.run_cli("real-test", "login", "on")
        self.assertEqual((code, json.loads(out)), (0, {"feature": "login", "real_test": True}))
        self.run_cli("update", "login", "T2", "dev")
        self.run_cli("update", "login", "T2", "review")
        code, _, err = self.run_cli("update", "login", "T2", "done", "--note", REVIEW)
        self.assertEqual((code, "allowed: real-testing, dev" in err), (1, True))
        code, out, _ = self.run_cli("real-test", "login", "off")
        self.assertEqual((code, json.loads(out)["real_test"], self.stored()["real_test"]), (0, False, False))
        code, out, _ = self.run_cli("status", "login")
        self.assertEqual((code, out.splitlines()[0]), (0, "login (open, no real test): 1 of 2 tasks done"))

    def test_close_feature(self):
        self.run_cli("create", "login", "--test-command", "true", stdin=json.dumps(TASKS[:1]))
        code, out, err = self.run_cli("close-feature", "login")
        self.assertEqual((code, out, err), (1, "", "ERROR: login: task T1 is 'new', not 'done'\n"))
        self.run_cli("close-task", "login", "T1", CLOSED)
        code, out, _ = self.run_cli("close-feature", "login")
        self.assertEqual((code, json.loads(out)["status"], self.stored()["status"]), (0, "closed", "closed"))

    def test_error_goes_to_stderr_with_exit_code_1(self):
        code, out, err = self.run_cli("update", "login", "T1", "dev")
        self.assertEqual((code, out), (1, ""))
        self.assertTrue(err.startswith("ERROR: "))

    def test_verify_runs_the_real_test_command(self):
        self.run_cli("create", "login", "--test-command", "echo boom && exit 3", stdin=json.dumps(TASKS[:1]))
        self.run_cli("update", "login", "T1", "dev")
        self.run_cli("update", "login", "T1", "review")
        self.run_cli("update", "login", "T1", "real-testing", "--note", REVIEW)
        code, _, err = self.run_cli("update", "login", "T1", "done", "--note", REAL_TEST)
        self.assertEqual(code, 1)
        self.assertIn("boom", err)
        code, out, _ = self.run_cli("verify")
        self.assertEqual(code, 1)
        self.assertIn("FAIL: login: task T1 is 'real-testing', not 'done'", out)


if __name__ == "__main__":
    unittest.main()
