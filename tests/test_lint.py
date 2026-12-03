"""python3 -m unittest discover tests (typst と Noto Sans CJK JP が要る)"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
LINT = REPO / "lint.py"
HOOK = REPO / "hooks" / "slide_lint_hook.py"


def lint(src, *args):
    return subprocess.run(
        [sys.executable, str(LINT), f"examples/{src}", "--root", ".", *args],
        cwd=REPO, capture_output=True, text=True,
    )


class LintTest(unittest.TestCase):
    def test_clean(self):
        out = lint("clean.typ", "--orphan")
        self.assertEqual((out.returncode, out.stdout), (0, ""))

    def test_overflow(self):
        out = lint("overflow.typ")
        self.assertEqual(out.returncode, 1)
        self.assertEqual(out.stdout.strip(), "slide 2: 2ページに溢れています (p.2-3)")

    def test_orphan(self):
        out = lint("orphan.typ", "--orphan")
        self.assertEqual(out.returncode, 1)
        # 子を持つ親の項目と、最終行が長い項目は報告しない
        self.assertEqual(out.stdout.strip().splitlines(), [
            "p.1: 箇条書きの最終行が3文字だけです",
            "p.2: 箇条書きの最終行が2文字だけです",
        ])

    def test_orphan_off_by_default(self):
        self.assertEqual(lint("orphan.typ").returncode, 0)

    def test_compile_error(self):
        with tempfile.TemporaryDirectory() as d:
            bad = Path(d) / "bad.typ"
            bad.write_text('#import "nope.typ": *\n')
            out = subprocess.run([sys.executable, str(LINT), str(bad)], capture_output=True, text=True)
        self.assertEqual(out.returncode, 2)


class HookTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        for f in (REPO / "examples").glob("*.typ"):
            shutil.copy(f, self.dir)
        shutil.copy(REPO / "ledger.typ", self.dir)
        theme = self.dir / "theme.typ"
        theme.write_text(theme.read_text().replace('"../ledger.typ"', '"ledger.typ"'))
        shutil.copy(self.dir / "overflow.typ", self.dir / "main.typ")

    def tearDown(self):
        self.tmp.cleanup()

    def run_hook(self, payload, env_root=None):
        env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}
        if env_root:
            env["CLAUDE_PROJECT_DIR"] = env_root
        else:
            payload = {**payload, "cwd": str(self.dir)}
        out = subprocess.run(
            [sys.executable, str(HOOK), "main.typ"],
            input=json.dumps(payload), capture_output=True, text=True, env=env,
        )
        self.assertEqual(out.returncode, 0)
        if not out.stdout.strip():
            return None
        return json.loads(out.stdout)["hookSpecificOutput"]["additionalContext"]

    def test_claude_edit_typ(self):
        ctx = self.run_hook({"tool_name": "Edit", "tool_input": {"file_path": "main.typ"}},
                            env_root=str(self.dir))
        self.assertEqual(ctx, "slide lint: slide 2: 2ページに溢れています (p.2-3)")

    def test_claude_edit_other(self):
        self.assertIsNone(self.run_hook({"tool_name": "Write", "tool_input": {"file_path": "a.md"}}))

    def test_bash(self):
        ctx = self.run_hook({"tool_name": "Bash", "tool_input": {"command": "cat > main.typ <<EOF"}})
        self.assertIn("slide 2", ctx)

    def test_codex_patch(self):
        patch = "*** Begin Patch\n*** Update File: main.typ\n@@\n*** End Patch"
        ctx = self.run_hook({"tool_name": "apply_patch", "tool_input": {"command": patch}})
        self.assertIn("slide 2", ctx)

    def test_codex_patch_other(self):
        patch = "*** Begin Patch\n*** Update File: x.py\n*** End Patch"
        self.assertIsNone(self.run_hook({"tool_name": "apply_patch", "tool_input": {"command": patch}}))

    def test_clean_returns_nothing(self):
        shutil.copy(self.dir / "clean.typ", self.dir / "main.typ")
        self.assertIsNone(self.run_hook({"tool_name": "Edit", "tool_input": {"file_path": "main.typ"}}))


if __name__ == "__main__":
    unittest.main()
