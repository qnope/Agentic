#!/usr/bin/env python3
"""Web view of the progress of the tdd-loop workflow: which agent works on which task now. Standard library only.

Start it from the project root: `python3 mcp-servers/tdd-progress/web.py`, then open the address it prints.
The page `web.html` asks `/api/progress` every second: the answer is read again from `specs/<feature>/progress.json`.
This program changes no file.
"""
import argparse
import json
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

sys.dont_write_bytecode = True  # No __pycache__ in the project.
import progress  # noqa: E402

# The status of a task says which agent holds it.
AGENTS = {"dev": "tdd-developer", "review": "tdd-reviewer", "real-testing": "tdd-real-tester"}
MAX_EVENTS = 100
PAGE = Path(__file__).with_name("web.html")


def _state(data, task):
    """What the page shows for a task: its status, `waiting` or `ready` for a new task, `escalated` after 3 rejections."""
    if progress._escalated(task):
        return "escalated"
    if task["status"] == "new":
        return "waiting" if progress._unfinished_dependencies(data, task) else "ready"
    return task["status"]


def _feature(root, path):
    """Read one progress file. Return the feature as the page shows it, or with `error` when the file cannot be used."""
    feature = {"feature": path.parent.name, "updated": None}
    try:
        feature["updated"] = path.stat().st_mtime
        data = json.loads(path.read_text())
        tasks = []
        for task in data["tasks"]:
            state = _state(data, task)
            tasks.append({
                "id": task["id"], "title": task["title"], "status": task["status"], "state": state,
                "agent": AGENTS.get(state), "rejections": task["rejections"],
                "waiting_for": progress._unfinished_dependencies(data, task) if state == "waiting" else [],
                "note": task.get("note", ""), "review": task.get("review", ""),
                "real_testing": task.get("real_testing", ""), "worktree": task.get("worktree"), "since": None,
            })
        return {**feature, "status": data["status"], "test_command": data["test_command"], "tasks": tasks}
    except (OSError, ValueError, LookupError, TypeError, AttributeError, progress.ProgressError) as error:
        reason = f"{type(error).__name__}: {error}"
        return {**feature, "error": f"{path.relative_to(root).as_posix()} cannot be used ({reason})"}


class View:
    """What the page shows. It keeps the status of each task it saw, to say what changed since, and when."""

    def __init__(self, root):
        self.root = Path(root).resolve()
        self.seen = {}    # feature -> {None: status of the feature, task id: status of the task}
        self.since = {}   # (feature, task id) -> time of the last change that was seen
        self.events = []  # The changes that were seen, newest first.
        self.lock = threading.Lock()

    def _compare(self, feature):
        """Record what changed in a feature since the last look. The time of a change is the time of the file."""
        name = feature["feature"]
        now = {None: feature["status"], **{task["id"]: task["status"] for task in feature["tasks"]}}
        before, self.seen[name] = self.seen.get(name, now), now
        for key, status in now.items():
            if before.get(key, status) != status:
                self.since[name, key] = feature["updated"]
                self.events.insert(0, {"time": feature["updated"], "feature": name, "task": key,
                                       "from": before[key], "to": status})
        del self.events[MAX_EVENTS:]
        for task in feature["tasks"]:
            task["since"] = self.since.get((name, task["id"]))

    def snapshot(self):
        """Read every feature of the project. Return the features, the agents at work and the changes seen."""
        with self.lock:
            features = [_feature(self.root, path) for path in sorted((self.root / "specs").glob("*/progress.json"))]
            for feature in features:
                if "error" not in feature:
                    self._compare(feature)
            agents = [{"agent": task["agent"], "feature": feature["feature"], "task": task["id"], "title": task["title"],
                       "rejections": task["rejections"], "worktree": task["worktree"], "since": task["since"]}
                      for feature in features for task in feature.get("tasks", ()) if task["agent"]]
            return {"project": self.root.name, "root": str(self.root), "time": time.time(),
                    "max_rejections": progress.MAX_REJECTIONS, "features": features, "agents": agents,
                    "events": list(self.events)}


def server(root, host, port):
    """Return the HTTP server of a project, not started. `/` is the page and `/api/progress` is the snapshot."""
    view = View(root)

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            path = urlsplit(self.path).path
            if path == "/":
                self.answer(200, "text/html; charset=utf-8", PAGE.read_bytes())
            elif path == "/api/progress":
                self.answer(200, "application/json", json.dumps(view.snapshot()).encode())
            else:
                self.answer(404, "text/plain; charset=utf-8", b"Not found. The page is at /\n")

        def answer(self, code, kind, body):
            self.send_response(code)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *arguments):
            """Print nothing: the page asks once per second."""

    return ThreadingHTTPServer((host, port), Handler)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", default=".", help="project root (default: current folder)")
    parser.add_argument("--host", default="127.0.0.1", help="address to listen on (default: 127.0.0.1, this machine only)")
    parser.add_argument("--port", type=int, default=8765, help="port to listen on (default: 8765). 0 takes a free port")
    parser.add_argument("--open", action="store_true", help="open the page in the browser")
    args = parser.parse_args(argv)
    try:
        http = server(args.root, args.host, args.port)
    except OSError as error:
        print(f"ERROR: cannot listen on {args.host} port {args.port}: {error}. Give another port with --port.",
              file=sys.stderr)
        return 1
    address = f"http://{args.host}:{http.server_address[1]}/"
    print(f"TDD progress of {Path(args.root).resolve()}: {address} (Ctrl+C stops it)", flush=True)
    if args.open:
        webbrowser.open(address)
    try:
        http.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        http.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
