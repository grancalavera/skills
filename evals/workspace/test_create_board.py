#!/usr/bin/env python3
"""Tests for the workspace skill's create-board script, against a fake gh.

The fake gh keeps its state in a JSON file, so create-board and init see the
same board. No real board is created.

Run: python3 evals/workspace/test_create_board.py
"""

import json
import os
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[2] / "skills" / "workspace" / "scripts"
ROLES = ["needs-triage", "needs-info", "ready-for-agent", "ready-for-human",
         "in-progress", "in-review", "done", "wontfix"]

FAKE_GH = textwrap.dedent('''\
    #!{python}
    import json, os, sys
    state_path = os.environ["FAKE_GH_STATE"]
    state = json.load(open(state_path))
    args = sys.argv[1:]
    state["calls"].append(args)
    def save():
        json.dump(state, open(state_path, "w"))
    def opt(flag):
        return args[args.index(flag) + 1]
    def out(value):
        save(); print(json.dumps(value)); sys.exit(0)
    if args[:2] == ["auth", "status"]:
        save(); print("  - Token scopes: " + state["scopes"], file=sys.stderr); sys.exit(0)
    if args[:2] == ["api", "user"]:
        save(); print(state["login"]); sys.exit(0)
    if args[:2] == ["project", "list"]:
        out({{"projects": [b for b in state["boards"] if b["owner"] == opt("--owner")]}})
    if args[:2] == ["project", "create"]:
        number = len(state["boards"]) + 1
        board = {{"owner": opt("--owner"), "title": opt("--title"), "number": number,
                  "id": f"PVT_{{number}}", "url": f"https://github.com/x/{{opt('--owner')}}/projects/{{number}}",
                  "options": [{{"name": n, "id": n}} for n in ("Todo", "In Progress", "Done")]}}
        state["boards"].append(board)
        out(board)
    def find():
        return next(b for b in state["boards"] if b["owner"] == opt("--owner") and b["number"] == int(args[2]))
    if args[:2] == ["project", "view"]:
        out(find())
    if args[:2] == ["project", "field-list"]:
        b = find()
        out({{"fields": [{{"name": "Title", "id": "F_title"}},
                         {{"name": "Status", "id": f"PVTSSF_{{b['number']}}", "options": b["options"]}}]}})
    if args[:2] == ["api", "graphql"]:
        body = json.loads(sys.stdin.read())
        number = int(body["variables"]["fieldId"].split("_")[1])
        b = next(b for b in state["boards"] if b["number"] == number)
        b["options"] = [{{"name": o["name"], "id": "OPT_" + o["name"]}} for o in body["variables"]["options"]]
        out({{"data": {{"updateProjectV2Field": {{"projectV2Field": {{"options": b["options"]}}}}}}}})
    save(); print("fake gh: unhandled " + " ".join(args), file=sys.stderr); sys.exit(2)
''')


class CreateBoardTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        tmp = Path(self.tmp.name)
        self.bin = tmp / "bin"
        self.bin.mkdir()
        gh = self.bin / "gh"
        gh.write_text(FAKE_GH.format(python=sys.executable))
        gh.chmod(0o755)
        for tool in ("git", "claude"):
            (self.bin / tool).symlink_to("/usr/bin/true")
        self.state = tmp / "state.json"
        self.write_state(scopes="'gist', 'project', 'repo'", boards=[])
        self.root = tmp / "my-workspace"
        self.root.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def write_state(self, scopes, boards):
        self.state.write_text(json.dumps({"scopes": scopes, "boards": boards, "calls": [], "login": "someone"}))

    def read_state(self):
        return json.loads(self.state.read_text())

    def run_script(self, name, *args):
        env = {**os.environ, "PATH": f"{self.bin}:{os.environ['PATH']}", "FAKE_GH_STATE": str(self.state)}
        return subprocess.run([sys.executable, str(SCRIPTS / name), *args], cwd=self.root, env=env,
                              capture_output=True, text=True)

    def test_creates_the_eight_lanes_in_order_and_init_accepts_it(self):
        result = self.run_script("create-board", "an-org")
        self.assertEqual(result.returncode, 0, result.stderr)
        board = self.read_state()["boards"][0]
        self.assertEqual(board["title"], "my-workspace")
        self.assertEqual([o["name"] for o in board["options"]], ROLES)
        self.assertIn("Number: 1", result.stdout)
        self.assertIn("init an-org 1", result.stdout)

        init = self.run_script("init", "an-org", "1")
        self.assertEqual(init.returncode, 0, init.stdout + init.stderr)
        self.assertIn("Status has all eight lanes", init.stdout)
        self.assertNotIn("options with no role", init.stdout)

    def test_uses_the_title_given(self):
        result = self.run_script("create-board", "a-user", "Team board")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.read_state()["boards"][0]["title"], "Team board")

    def test_resolves_at_me_to_the_login(self):
        result = self.run_script("create-board", "@me")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.read_state()["boards"][0]["owner"], "someone")

    def test_refuses_a_title_the_owner_already_has(self):
        existing = {"owner": "an-org", "title": "my-workspace", "number": 7, "url": "https://example/7",
                    "options": []}
        self.write_state(scopes="'project', 'repo'", boards=[existing])
        result = self.run_script("create-board", "an-org")
        self.assertEqual(result.returncode, 1)
        self.assertIn("already has a board titled 'my-workspace'", result.stderr)
        state = self.read_state()
        self.assertEqual(state["boards"], [existing])
        self.assertFalse(any(c[:2] in (["project", "create"], ["api", "graphql"]) for c in state["calls"]))

    def test_same_title_under_another_owner_is_fine(self):
        other = {"owner": "someone-else", "title": "my-workspace", "number": 1, "url": "", "options": []}
        self.write_state(scopes="'project'", boards=[other])
        result = self.run_script("create-board", "an-org")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_exits_1_without_the_project_scope(self):
        self.write_state(scopes="'gist', 'repo'", boards=[])
        result = self.run_script("create-board", "an-org")
        self.assertEqual(result.returncode, 1)
        self.assertIn("gh auth refresh -s project", result.stderr)
        self.assertEqual([c[:2] for c in self.read_state()["calls"]], [["auth", "status"]])

    def test_usage(self):
        self.assertEqual(self.run_script("create-board").returncode, 1)
        self.assertEqual(self.run_script("create-board", "a", "b", "c").returncode, 1)


if __name__ == "__main__":
    unittest.main()
