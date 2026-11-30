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
NOTES = {"real-testing": REVIEW, "done": REAL_TEST}
ADDRESS = r"http://127\.0\.0\.1:\d+/"
DIRECT = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # No proxy between the test and the server.


def get(url):
    """Return (status, headers, text) of one GET."""
    with DIRECT.open(url, timeout=5) as answer:
        return answer.status, answer.headers, answer.read().decode()


class Base(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()

    def create(self, feature="login", tasks=TASKS):
        progress.create(self.root, feature, "run-tests", tasks)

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
        return (self.root / "specs" / feature / "progress.json").stat().st_mtime


class SnapshotTest(Base):
    def setUp(self):
        super().setUp()
        self.view = web.View(self.root)

    def tasks(self, feature=0):
        return {task["id"]: task for task in self.view.snapshot()["features"][feature]["tasks"]}

    def test_gives_the_agent_that_works_on_each_task(self):
        self.create()
        self.move("T1", "dev")
        self.move("T2", "dev", "review")
        self.move("T3", "dev", "review", "real-testing")
        agents = self.view.snapshot()["agents"]
        self.assertEqual([(a["agent"], a["feature"], a["task"], a["title"]) for a in agents], [
            ("tdd-developer", "login", "T1", "Reject an empty password"),
            ("tdd-reviewer", "login", "T2", "Hash the password"),
            ("tdd-real-tester", "login", "T3", "Lock after 3 failures"),
        ])

    def test_gives_the_state_of_each_task(self):
        self.create()
        self.move("T1", "dev", "review", "real-testing", "done")
        self.move("T2", "dev", "review", "dev")
        tasks = self.tasks()
        self.assertEqual({task_id: (task["state"], task["agent"]) for task_id, task in tasks.items()}, {
            "T1": ("done", None), "T2": ("dev", "tdd-developer"), "T3": ("ready", None), "T4": ("waiting", None)})
        self.assertEqual((tasks["T3"]["waiting_for"], tasks["T4"]["waiting_for"]), ([], ["T3"]))
        self.assertEqual((tasks["T1"]["review"], tasks["T1"]["real_testing"]), (REVIEW, REAL_TEST))
        self.assertEqual((tasks["T2"]["rejections"], tasks["T2"]["note"]), (1, REMARKS))

    def test_a_task_rejected_3_times_waits_for_the_human_partner_and_has_no_agent(self):
        self.create()
        self.move("T1", "dev", "review", "dev", "review", "dev", "review", "dev")
        snapshot = self.view.snapshot()
        task = snapshot["features"][0]["tasks"][0]
        self.assertEqual((task["status"], task["state"], task["agent"], task["rejections"]), ("dev", "escalated", None, 3))
        self.assertEqual((snapshot["agents"], snapshot["max_rejections"]), ([], 3))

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
        self.move("T1", "dev", "review", "real-testing", "done", feature="signup")
        with patch.object(progress, "run_tests", return_value=(0, "all green")):
            self.assertEqual(progress.verify(self.root), [])
        snapshot = self.view.snapshot()
        self.assertEqual([(f["feature"], f["status"], f["test_command"], f["updated"]) for f in snapshot["features"]],
                         [("login", "open", "run-tests", self.changed()),
                          ("signup", "closed", "run-tests", self.changed("signup"))])
        self.assertEqual((snapshot["project"], snapshot["root"]), (self.root.name, str(self.root)))

    def test_a_project_with_no_feature_gives_empty_lists(self):
        snapshot = self.view.snapshot()
        self.assertEqual((snapshot["features"], snapshot["agents"], snapshot["events"]), ([], [], []))

    def test_a_progress_file_that_cannot_be_read_does_not_hide_the_other_features(self):
        self.create()
        for name, text in (("broken", "{not json"), ("empty", "{}")):
            (self.root / "specs" / name).mkdir()
            (self.root / "specs" / name / "progress.json").write_text(text)
        features = self.view.snapshot()["features"]
        self.assertEqual([f["feature"] for f in features], ["broken", "empty", "login"])
        self.assertIn("specs/broken/progress.json", features[0]["error"])
        self.assertIn("specs/empty/progress.json", features[1]["error"])
        self.assertEqual(len(features[2]["tasks"]), 4)

    def test_a_status_change_is_an_event_and_starts_the_time_of_the_task(self):
        self.create()
        self.assertEqual(self.view.snapshot()["events"], [])
        self.move("T1", "dev")
        snapshot = self.view.snapshot()
        self.assertEqual(snapshot["events"], [
            {"time": self.changed(), "feature": "login", "task": "T1", "from": "new", "to": "dev"}])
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
        for status in ("dev", "review", "dev", "review", "real-testing", "done"):
            self.move("T1", status)
            self.view.snapshot()
        with patch.object(progress, "run_tests", return_value=(0, "all green")):
            progress.verify(self.root)
        events = self.view.snapshot()["events"]
        self.assertEqual([(event["task"], event["from"], event["to"]) for event in events], [
            (None, "open", "closed"), ("T1", "real-testing", "done"), ("T1", "review", "real-testing"),
            ("T1", "dev", "review"), ("T1", "review", "dev"), ("T1", "dev", "review"), ("T1", "new", "dev")])

    def test_keeps_only_the_newest_events(self):
        self.create()
        self.view.snapshot()
        with patch.object(web, "MAX_EVENTS", 2):
            for task_id in ("T1", "T2", "T3"):
                self.move(task_id, "dev")
                events = self.view.snapshot()["events"]
        self.assertEqual([event["task"] for event in events], ["T3", "T2"])


class HttpTest(Base):
    def setUp(self):
        super().setUp()
        self.server = web.server(self.root, "127.0.0.1", 0)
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

    def test_the_root_gives_the_page(self):
        status, headers, text = get(self.url + "/")
        self.assertEqual((status, headers.get_content_type()), (200, "text/html"))
        self.assertEqual(text, Path(web.__file__).with_name("web.html").read_text())

    def test_no_file_of_the_project_is_served(self):
        self.create()
        for path in ("/specs/login/progress.json", "/web.py", "/api"):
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

    def test_serves_the_current_folder_and_leaves_no_bytecode_in_the_project(self):
        folder = self.root / "mcp-servers" / "tdd-progress"
        folder.mkdir(parents=True)
        for name in ("web.py", "web.html", "progress.py"):
            shutil.copy(Path(web.__file__).with_name(name), folder)
        self.create()
        _, address = self.start(folder / "web.py", cwd=self.root)
        self.assertEqual(json.loads(get(address + "api/progress")[2])["features"][0]["feature"], "login")
        self.assertIn("<title>", get(address)[2])
        self.assertEqual(sorted(path.name for path in folder.iterdir()), ["progress.py", "web.html", "web.py"])

    def test_root_gives_the_project_to_serve(self):
        self.create()
        with tempfile.TemporaryDirectory() as elsewhere:
            _, address = self.start(Path(web.__file__).resolve(), "--root", str(self.root), cwd=elsewhere)
            snapshot = json.loads(get(address + "api/progress")[2])
        self.assertEqual((snapshot["root"], snapshot["features"][0]["feature"]), (str(self.root), "login"))

    def test_a_busy_port_is_refused_with_the_reason(self):
        error = io.StringIO()
        with socket.socket() as busy, contextlib.redirect_stderr(error):
            busy.bind(("127.0.0.1", 0))
            busy.listen()
            port = busy.getsockname()[1]
            code = web.main(["--root", str(self.root), "--port", str(port)])
        self.assertEqual(code, 1)
        self.assertIn(f"ERROR: cannot listen on 127.0.0.1 port {port}", error.getvalue())

    def test_open_shows_the_page_in_the_browser_and_ctrl_c_stops_the_server(self):
        for arguments, opened in ((["--open"], 1), ([], 0)):
            output = io.StringIO()
            with patch("webbrowser.open") as browser, contextlib.redirect_stdout(output), \
                    patch.object(ThreadingHTTPServer, "serve_forever", side_effect=KeyboardInterrupt):
                code = web.main(["--root", str(self.root), "--port", "0", *arguments])
            self.assertEqual((code, browser.call_count), (0, opened))
            self.assertRegex(output.getvalue(), ADDRESS)
            self.assertEqual([call.args[0] for call in browser.call_args_list],
                             re.findall(ADDRESS, output.getvalue())[:opened])


if __name__ == "__main__":
    unittest.main()
