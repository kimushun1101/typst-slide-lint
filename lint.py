"""Typst スライドの溢れ (と箇条書きの孤立行) をページ台帳から検査する。

終了コード: 0 = 問題なし、1 = 問題あり、2 = コンパイルエラー
"""

import argparse
import json
import subprocess
import sys
from collections import defaultdict


ROOT = None


def typst_eval(src, expr, inputs=()):
    cmd = ["typst", "eval", "--in", src]
    if ROOT:
        cmd += ["--root", ROOT]
    for i in inputs:
        cmd += ["--input", i]
    out = subprocess.run(cmd + [expr], capture_output=True, text=True)
    if out.returncode != 0:
        print(out.stderr.strip())
        sys.exit(2)
    return json.loads(out.stdout)


def check_overflow(src):
    pages = defaultdict(list)
    for rec in typst_eval(src, "query(<page-ledger>).map(m => m.value)"):
        pages[rec["slide"]].append(rec["page"])
    msgs = []
    for n, p in sorted(pages.items()):
        if len(p) > 1:
            msgs.append(f"slide {n}: {len(p)}ページに溢れています (p.{p[0]}-{p[-1]})")
    return msgs


def pt(s):
    return float(s.removesuffix("pt"))


def check_orphan(src, body_size, min_chars):
    expr = "query(<item-probe>).map(m => (m.value, m.location().position()))"
    msgs = []
    start = None
    for kind, pos in typst_eval(src, expr, inputs=["probe=1"]):
        if kind == "start":
            start = pos
            continue
        wrapped = pt(pos["y"]) > pt(start["y"])
        tail = round((pt(pos["x"]) - pt(start["x"])) / body_size)
        if wrapped and tail <= min_chars:
            msgs.append(f"p.{start['page']}: 箇条書きの最終行が{tail}文字だけです")
    return msgs


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("src", help="検査する .typ (例: main.typ)")
    ap.add_argument("--orphan", action="store_true", help="箇条書きの孤立行も検査する")
    ap.add_argument("--body-size", type=float, default=22, help="本文の文字サイズ (pt)。孤立行の文字数の換算に使う")
    ap.add_argument("--min-chars", type=int, default=4, help="最終行がこの文字数以下なら孤立行とみなす")
    ap.add_argument("--root", help="typst の --root (テーマが入力ファイルより上の階層にある時)")
    args = ap.parse_args()
    global ROOT
    ROOT = args.root

    msgs = check_overflow(args.src)
    if args.orphan:
        msgs += check_orphan(args.src, args.body_size, args.min_chars)
    for m in msgs:
        print(m)
    sys.exit(1 if msgs else 0)


if __name__ == "__main__":
    main()
