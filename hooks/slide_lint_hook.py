"""Claude Code・Codex の PostToolUse hook から lint.py を走らせ、問題があれば AI に返す。

使い方: python3 hooks/slide_lint_hook.py <検査する .typ> [lint.py に渡す引数...]
"""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

LINT = Path(__file__).resolve().parent.parent / "lint.py"
PATCH_PATH = re.compile(r"^\*\*\* (?:Add|Update) File: (.+)$|^\*\*\* Move to: (.+)$", re.M)


def touched_typ(data):
    tool = data.get("tool_name", "")
    inp = data.get("tool_input", {})
    if tool in ("Edit", "MultiEdit", "Write"):  # Claude Code
        return inp.get("file_path", "").endswith(".typ")
    cmd = inp.get("command", "")
    if tool == "apply_patch":  # Codex
        return any(p.strip().endswith(".typ") for pair in PATCH_PATH.findall(cmd) for p in pair if p)
    if tool == "Bash":  # 両方: コマンド文字列に .typ が含まれるかだけを見る
        return ".typ" in cmd
    return False


def main():
    data = json.load(sys.stdin)
    if not touched_typ(data):
        return
    root = os.environ.get("CLAUDE_PROJECT_DIR") or data.get("cwd") or os.getcwd()
    out = subprocess.run(
        [sys.executable, str(LINT), *sys.argv[1:]],
        cwd=root, capture_output=True, text=True, timeout=60,
    )
    if out.returncode != 0:
        print(json.dumps({
            "hookSpecificOutput": {
                "hookEventName": "PostToolUse",
                "additionalContext": "slide lint: " + (out.stdout + out.stderr).strip(),
            }
        }, ensure_ascii=False))


if __name__ == "__main__":
    main()
