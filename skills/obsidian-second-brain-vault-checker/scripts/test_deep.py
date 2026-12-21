"""Run with python -B scripts/test_deep.py."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class Maintenance(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.note("CLAUDE.md", "Always review drafts.\n\n[[Old]]\n")
        self.note("skills/demo/SKILL.md", "---\nname: demo\n---\nNever review drafts.\n")
        self.note("Old.md", "---\nstatus: superseded\n---\nHistory")
        for name in ("A.md", "B.md", "sources/source.md", "ignore.md"):
            self.note(name, "Sample public paragraph. " * 10)
        self.config = {"raw_dir": "sources", "ignore": ["ignore.md"], "context_chars": 10}
        self.configure()

    def configure(self):
        self.note(".vaultlint.json", json.dumps(self.config))

    def note(self, path, text):
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(text.encode())

    def scan(self, mode, *options):
        command = [sys.executable, "-B", "-X", "utf8", str(Path(__file__).with_name("vault_lint.py")),
                   mode, str(self.root), "--json", *options]
        return subprocess.run(command, capture_output=True, encoding="utf8")

    def findings(self, mode, *options):
        p = self.scan(mode, *options)
        self.assertIn(p.returncode, (0, 1), p.stderr)
        return json.loads(p.stdout)["findings"]

    def test_modes_and_integrity(self):
        def state():
            return {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        before = state()
        daily = self.findings("check")
        deep = self.findings("deep")
        self.assertEqual(state(), before)
        self.assertEqual(set(deep) - set(daily),
                         {"large-context", "repeat-block", "opposing-rules", "retired-link"})
        for key in daily:
            self.assertEqual(daily[key], deep[key])
        self.assertEqual(len(deep["large-context"]), 2)
        self.assertIn("SKILL.md" + chr(96) + ":4", deep["opposing-rules"][0])
        self.assertIn("in 2 files", deep["repeat-block"][0])
        self.assertNotIn("Sample public", str(deep))

    def test_context_delta(self):
        before = json.loads(self.scan("deep").stdout)["context"]
        self.note("CLAUDE.md", "Brief.")
        after = json.loads(self.scan("deep").stdout)["context"]
        self.assertEqual(before["files"], 2)
        self.assertEqual(before["characters"] - after["characters"],
                         len("Always review drafts.\n\n[[Old]]\n") - len("Brief."))

    def test_options(self):
        self.assertEqual(self.scan("deep", "--only", "large-context", "--strict").returncode, 1)
        self.assertEqual(self.scan("check", "--only", "large-context").returncode, 2)
        self.config["disabled_rules"] = ["large-context"]
        self.configure()
        self.assertNotIn("large-context", self.findings("deep"))
        self.config["repeat_chars"] = -1
        self.configure()
        self.assertEqual(self.scan("deep").returncode, 2)

    def test_examples_and_ignored_paths(self):
        self.note("CLAUDE.md", "~~~\nAlways review drafts.\n~~~\n")
        self.assertFalse(self.findings("deep", "--only", "opposing-rules"))

    def test_report_safety(self):
        target = self.root / "A.md"
        before = target.read_bytes()
        self.assertEqual(self.scan("deep", "--report", str(target)).returncode, 2)
        self.assertEqual(target.read_bytes(), before)
        report = self.root / "review.md"
        self.findings("deep", "--report", str(report))
        self.assertIn("opposing-rules", report.read_text(encoding="utf8"))

    def test_also_counts_outside_files(self):
        outside = tempfile.TemporaryDirectory()
        self.addCleanup(outside.cleanup)
        extra = Path(outside.name) / "MEMORY.md"
        extra.write_text("Always keep drafts.\n" + "x" * 40 + "\n", encoding="utf8")
        base = json.loads(self.scan("deep").stdout)["context"]
        more = json.loads(self.scan("deep", "--also", str(extra)).stdout)["context"]
        self.assertEqual(more["files"], base["files"] + 1)
        self.assertEqual(more["characters"], base["characters"] + len(extra.read_text(encoding="utf8")))
        twice = json.loads(self.scan("deep", "--also", str(self.root / "CLAUDE.md")).stdout)["context"]
        self.assertEqual(twice, base)
        self.assertEqual(self.scan("deep", "--also", str(extra) + ".gone").returncode, 2)

    def kept(self, old, new):
        command = [sys.executable, "-B", "-X", "utf8", str(Path(__file__).with_name("vault_lint.py")),
                   "kept", "--old", str(old), "--new", str(new), "--json"]
        return subprocess.run(command, capture_output=True, encoding="utf8")

    def test_kept_split_and_loss(self):
        self.note("backup/index.md", "# Index\n\n- alpha\n- beta\n---\n")
        self.note("now/index.md", "# Index\n- alpha\n")
        self.note("now/sub/more.md", "- beta\n")
        p = self.kept(self.root / "backup", self.root / "now")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(json.loads(p.stdout)["kept"], 3)
        self.note("now/sub/more.md", "- gamma\n")
        p = self.kept(self.root / "backup", self.root / "now")
        self.assertEqual(p.returncode, 1)
        self.assertEqual(len(json.loads(p.stdout)["missing"]), 1)
        self.assertIn("index.md`:4", json.loads(p.stdout)["missing"][0])
        self.assertEqual(self.kept(self.root / "nowhere", self.root / "now").returncode, 2)
        self.note("now/backup/index.md", "- delta\n")
        self.assertEqual(self.kept(self.root / "now" / "backup", self.root / "now").returncode, 1)

    def test_kept_never_passes_blind(self):
        self.note("new/a.md", "alpha\n")
        self.note("empty/data.json", "{}")
        self.assertEqual(self.kept(self.root / "empty", self.root / "new").returncode, 2)
        self.note("mixed/a.md", "alpha\n")
        self.note("mixed/b.json", "{}")
        self.assertEqual(self.kept(self.root / "mixed", self.root / "new").returncode, 1)
        self.note("hidden/.claude/CLAUDE.md", "lost rule\n")
        self.assertEqual(self.kept(self.root / "hidden", self.root / "new").returncode, 1)
        (self.root / "new" / "latin.md").write_bytes(b"caf\xe9\n")
        self.assertEqual(self.kept(self.root / "mixed" / "a.md", self.root / "new").returncode, 2)

    def test_also_same_name_and_unmatched(self):
        base = json.loads(self.scan("deep").stdout)["context"]
        outside = tempfile.TemporaryDirectory()
        self.addCleanup(outside.cleanup)
        (Path(outside.name) / "CLAUDE.md").write_text("12345", encoding="utf8")
        command = [sys.executable, "-B", "-X", "utf8", str(Path(__file__).resolve().with_name("vault_lint.py")),
                   "deep", str(self.root), "--json", "--also", "CLAUDE.md"]
        run = subprocess.run(command, capture_output=True, encoding="utf8", cwd=outside.name)
        more = json.loads(run.stdout)["context"]
        self.assertEqual((more["files"], more["characters"]), (base["files"] + 1, base["characters"] + 5))
        unmatched = json.loads(self.scan("deep", "--also", str(self.root / "A.md")).stdout)["context"]
        self.assertEqual(unmatched["files"], base["files"] + 1)

    def test_trash_and_self_repeat(self):
        self.note("backup/a.md", "lost rule\n")
        self.note("vault/.trash/a.md", "lost rule\n")
        self.note("vault/b.md", "other\n")
        self.assertEqual(self.kept(self.root / "backup", self.root / "vault").returncode, 1)
        self.assertEqual(self.kept(self.root / "backup", self.root / "vault" / ".trash").returncode, 0)
        self.note("Solo.md", "Only one note says this long sentence here. " * 6)
        found = self.findings("deep", "--only", "repeat-block", "--also", str(self.root / "Solo.md"))
        self.assertNotIn("Solo.md", str(found))


if __name__ == "__main__":
    unittest.main()
