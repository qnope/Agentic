import asyncio
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from mcp import Client, StdioServerParameters

import server

TASKS = [{"id": "T1", "title": "Reject an empty password"},
         {"id": "T2", "title": "Lock after 3 failures", "depends_on": ["T1"]}]
CREATE = {"feature": "login", "test_command": "exit 0", "tasks": TASKS}


async def session(target, calls):
    """Open one client session, run the tool calls in order, return (tool names, results)."""
    async with Client(target) as client:
        names = sorted(tool.name for tool in (await client.list_tools()).tools)
        return names, [await client.call_tool(name, arguments) for name, arguments in calls]


def text(result):
    return result.content[0].text


class ServerTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.specs = Path(folder.name) / "specs" / self.root.resolve().name  # The features of the project, in the home.
        environment = patch.dict(os.environ, {"TDD_PROGRESS_ROOT": str(self.root), "HOME": folder.name,
                                              "USERPROFILE": folder.name})
        environment.start()
        self.addCleanup(environment.stop)

    def call(self, *calls):
        return asyncio.run(session(server.server, calls))

    def test_exposes_the_eleven_tools(self):
        names, _ = self.call()
        self.assertEqual(names, ["progress_close_feature", "progress_close_task", "progress_create", "progress_next",
                                 "progress_pull_request", "progress_real_test", "progress_review_comment",
                                 "progress_status", "progress_summary", "progress_update", "progress_user_comment"])

    def test_runs_a_task_from_new_to_done(self):
        _, results = self.call(
            ("progress_create", CREATE),
            ("progress_next", {"feature": "login"}),
            ("progress_update", {"feature": "login", "task_id": "T1", "status": "dev"}),
            ("progress_update", {"feature": "login", "task_id": "T1", "status": "review"}),
            ("progress_update", {"feature": "login", "task_id": "T1", "status": "real-testing",
                                 "note": "APPROVED\n- test_rejects_empty_password"}),
            ("progress_update", {"feature": "login", "task_id": "T1", "status": "done",
                                 "note": "PASSED\n- B1: ran the program with an empty password -> it refused"}),
            ("progress_status", {"feature": "login"}),
            ("progress_status", {}),
        )
        self.assertFalse(any(result.is_error for result in results))
        self.assertEqual([task["id"] for task in json.loads(text(results[1]))["ready"]], ["T1"])
        self.assertEqual(json.loads(text(results[6]))["remaining"], ["T2"])
        self.assertEqual(json.loads(text(results[7]))["features"][0]["feature"], "login")
        for result in results[6:8]:
            self.assertEqual(json.loads(text(result))["dashboard"].splitlines(), [
                "login (open): 1 of 2 tasks done",
                "  TASK  STATUS  REJECTIONS  TITLE",
                "  T1    done    0           Reject an empty password",
                "  T2    new     0           Lock after 3 failures",
            ])
        stored = json.loads((self.specs / "login" / "progress.json").read_text())
        self.assertEqual([task["status"] for task in stored["tasks"]], ["done", "new"])
        self.assertEqual(json.loads(text(results[5]))["commit"], "")

    def test_runs_a_task_with_no_real_test_from_review_to_done(self):
        approved = "APPROVED\n- test_rejects_empty_password"
        _, results = self.call(
            ("progress_create", {**CREATE, "real_test": False}),
            ("progress_next", {"feature": "login"}),
            ("progress_update", {"feature": "login", "task_id": "T1", "status": "dev"}),
            ("progress_update", {"feature": "login", "task_id": "T1", "status": "review"}),
            ("progress_update", {"feature": "login", "task_id": "T1", "status": "real-testing", "note": approved}),
            ("progress_update", {"feature": "login", "task_id": "T1", "status": "done", "note": approved}),
            ("progress_status", {"feature": "login"}),
            ("progress_summary", {"feature": "login"}),
        )
        self.assertEqual([result.is_error for result in results], [False] * 4 + [True] + [False] * 3)
        self.assertFalse(json.loads(text(results[1]))["real_test"])
        self.assertIn("feature 'login' has no real test", text(results[4]))
        self.assertEqual(json.loads(text(results[5]))["status"], "done")
        self.assertEqual(json.loads(text(results[6]))["dashboard"].splitlines()[0],
                         "login (open, no real test): 1 of 2 tasks done")
        self.assertFalse(json.loads(text(results[7]))["real_test"])
        stored = json.loads((self.specs / "login" / "progress.json").read_text())
        self.assertEqual((stored["real_test"], stored["tasks"][0]["review"], "real_testing" in stored["tasks"][0]),
                         (False, approved, False))

    def test_turns_the_real_test_of_a_feature_off_and_on(self):
        _, results = self.call(
            ("progress_create", CREATE),
            ("progress_next", {"feature": "login"}),
            ("progress_real_test", {"feature": "login", "real_test": False}),
            ("progress_next", {"feature": "login"}),
            ("progress_real_test", {"feature": "login", "real_test": True}),
            ("progress_real_test", {"feature": "signup", "real_test": False}),
        )
        self.assertEqual([result.is_error for result in results], [False] * 5 + [True])
        self.assertEqual([json.loads(text(results[index]))["real_test"] for index in (1, 2, 3, 4)],
                         [True, False, False, True])
        self.assertIn("no progress file", text(results[5]))
        stored = json.loads((self.specs / "login" / "progress.json").read_text())
        self.assertTrue(stored["real_test"])

    def test_keeps_the_comments_of_a_rejection_and_gives_them_in_the_summary(self):
        rejected, failed = "REJECTED\n- no test for B1", "FAILED\n- B1: it printed nothing"
        _, results = self.call(
            ("progress_create", CREATE),
            ("progress_update", {"feature": "login", "task_id": "T1", "status": "dev"}),
            ("progress_update", {"feature": "login", "task_id": "T1", "status": "review"}),
            ("progress_review_comment", {"feature": "login", "task_id": "T1", "comment": rejected}),
            ("progress_user_comment", {"feature": "login", "task_id": "T1", "comment": failed}),
            ("progress_summary", {"feature": "login"}),
            ("progress_user_comment", {"feature": "login", "task_id": "T1", "comment": " "}),
        )
        self.assertEqual([result.is_error for result in results], [False] * 6 + [True])
        self.assertEqual(json.loads(text(results[3]))["comment"], rejected)
        task = json.loads(text(results[5]))["tasks"][0]
        self.assertEqual((task["attempts"], task["review_comments"][0]["comment"], task["user_comments"][0]["comment"]),
                         (1, rejected, failed))
        self.assertIn("| T1 | Reject an empty password | 1 | unknown |", json.loads(text(results[5]))["table"])
        self.assertIn("empty", text(results[6]))
        stored = json.loads((self.specs / "login" / "progress.json").read_text())
        self.assertEqual((len(stored["review_comments"]), len(stored["user_comments"])), (1, 1))

    def test_closes_a_task_directly_whatever_its_status(self):
        note = "The human partner tested it by hand."
        _, results = self.call(
            ("progress_create", CREATE),
            ("progress_update", {"feature": "login", "task_id": "T1", "status": "dev"}),
            ("progress_close_task", {"feature": "login", "task_id": "T1", "note": note}),
            ("progress_close_task", {"feature": "login", "task_id": "T2", "note": " "}),
            ("progress_close_task", {"feature": "login", "task_id": "T1", "note": note}),
            ("progress_close_task", {"feature": "login", "task_id": "T2", "note": note}),
            ("progress_next", {"feature": "login"}),
        )
        self.assertEqual([result.is_error for result in results], [False, False, False, True, True, False, False])
        closed = json.loads(text(results[2]))
        self.assertEqual((closed["status"], closed["closed"], closed["commit"]), ("done", note, ""))
        self.assertIn("needs a note", text(results[3]))
        self.assertIn("already done", text(results[4]))
        self.assertTrue(json.loads(text(results[6]))["finished"])
        stored = json.loads((self.specs / "login" / "progress.json").read_text())
        self.assertEqual([(task["status"], task["closed"]) for task in stored["tasks"]], [("done", note)] * 2)

    def test_closes_a_feature_whose_tasks_are_all_done(self):
        note = "The human partner tested it by hand."
        _, results = self.call(
            ("progress_create", {**CREATE, "tasks": TASKS[:1]}),
            ("progress_close_feature", {"feature": "login"}),
            ("progress_close_task", {"feature": "login", "task_id": "T1", "note": note}),
            ("progress_close_feature", {"feature": "login"}),
            ("progress_close_feature", {"feature": "signup"}),
        )
        self.assertEqual([result.is_error for result in results], [False, True, False, False, True])
        self.assertIn("login: task T1 is 'new', not 'done'", text(results[1]))
        self.assertEqual((json.loads(text(results[3]))["status"], json.loads(text(results[3]))["finished"]),
                         ("closed", True))
        self.assertIn("no progress file", text(results[4]))
        stored = json.loads((self.specs / "login" / "progress.json").read_text())
        self.assertEqual(stored["status"], "closed")

    def test_refused_move_returns_the_reason(self):
        _, results = self.call(
            ("progress_create", CREATE),
            ("progress_update", {"feature": "login", "task_id": "T1", "status": "review"}),
            ("progress_update", {"feature": "login", "task_id": "T2", "status": "dev"}),
            ("progress_pull_request", {"feature": "login"}),
        )
        self.assertEqual([result.is_error for result in results], [False, True, True, True])
        self.assertIn("allowed: dev", text(results[1]))
        self.assertIn("not done: T1", text(results[2]))
        self.assertIn("login: task T1 is 'new', not 'done'", text(results[3]))

    def test_works_as_a_real_process_over_stdio(self):
        script = str(Path(server.__file__).resolve())
        process = StdioServerParameters(command=sys.executable, args=[script], cwd=str(self.root),
                                        env={k: v for k, v in os.environ.items() if k != "TDD_PROGRESS_ROOT"})
        names, results = asyncio.run(session(process, [("progress_create", CREATE)]))
        self.assertEqual(len(names), 11)
        self.assertFalse(results[0].is_error)
        self.assertTrue((self.specs / "login" / "progress.json").exists())

    def test_the_server_process_leaves_no_bytecode_in_the_project(self):
        folder = self.root / "mcp-servers" / "tdd-progress"
        folder.mkdir(parents=True)
        for name in ("server.py", "progress.py"):
            shutil.copy(Path(server.__file__).with_name(name), folder)
        process = StdioServerParameters(command=sys.executable, args=[str(folder / "server.py")], cwd=str(self.root),
                                        env={k: v for k, v in os.environ.items() if not k.startswith("PYTHON")})
        _, results = asyncio.run(session(process, [("progress_create", CREATE)]))
        self.assertFalse(results[0].is_error)
        self.assertEqual(sorted(path.name for path in folder.iterdir()), ["progress.py", "server.py"])



if __name__ == "__main__":
    unittest.main()
