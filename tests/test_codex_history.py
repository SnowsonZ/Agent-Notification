import json
import os
import sqlite3
import subprocess
import tempfile
import unittest
from pathlib import Path

CLI = Path(__file__).resolve().parents[1] / "bin/session-manager"


class CodexHistoryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.root = self.home / "test #1"
        self.root.mkdir()
        self.path = self.root / "state_5.sqlite"
        db = sqlite3.connect(self.path)
        self.addCleanup(db.close)
        db.execute("PRAGMA journal_mode=WAL")
        db.execute(
            "CREATE TABLE threads (id TEXT PRIMARY KEY, title, cwd, source, "
            "archived, updated_at, preview, rollout_path)"
        )
        for n in (1, 2):
            db.execute(
                "INSERT INTO threads VALUES (?, '虹桥', ?, 'vscode', ?, ?, 'private', ?)",
                (f"id-{n}", f"/Test_{n}", n == 1, n, f"rollout-{n}.jsonl.zst"),
            )
        db.commit()

    def cli(self, *args, root=None, check=True):
        return subprocess.run(
            [CLI, "codex-history", *args],
            env={
                **os.environ,
                "HOME": str(self.home),
                "CODEX_HOME": str(root or self.root),
            },
            text=True,
            capture_output=True,
            check=check,
        )

    def test_exact(self):
        inbox = self.home / ".local/state/session-manager/inbox.sqlite"
        inbox.parent.mkdir(parents=True)
        inbox.write_bytes(b"stale")
        data = json.loads(self.cli("--id", "id-1").stdout)
        self.assertEqual(data["source"], "codex-native")
        self.assertEqual(
            data["sessions"],
            [
                {
                    "provider": "codex",
                    "session_id": "id-1",
                    "title": "虹桥",
                    "cwd": "/Test_1",
                    "source": "vscode",
                    "archived": True,
                    "updated_at": 1,
                }
            ],
        )
        self.assertEqual(inbox.read_bytes(), b"stale")
        self.assertEqual(json.loads(self.cli("--id", "id-").stdout)["sessions"], [])

    def test_query(self):
        def search(keyword):
            return [
                s["session_id"]
                for s in json.loads(self.cli("--query", keyword).stdout)["sessions"]
            ]

        self.assertEqual(search("虹桥"), ["id-2", "id-1"])
        self.assertEqual(search("test_2"), ["id-2"])
        self.assertEqual(search("%"), [])
        self.assertNotEqual(self.cli("--query", " ", check=False).returncode, 0)
        missing = self.cli("--query", "test", root=self.home, check=False)
        self.assertNotEqual(missing.returncode, 0)
        self.assertFalse((self.home / "state_5.sqlite").exists())
        self.assertFalse((self.home / ".local").exists())
