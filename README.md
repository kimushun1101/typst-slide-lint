# typst-slide-lint

Typst のスライドで、1 枚のスライドが次のページへ溢れたことを検知するスクリプトと、
Claude Code・Codex の PostToolUse hook です。AI エージェントが `.typ` を編集するたびに検査し、
溢れていればその結果を AI に返します。

## 仕組み

テーマのフッターで、ページごとに「何枚目のスライドか」を `metadata` として記録します (ページ台帳)。

```typ
#import "ledger.typ": page-ledger

// set page(footer: ...) の中で
footer: context {
  let n = slide-no.get().first()  // テーマのスライド番号のカウンター
  page-ledger(n)
  ...
}
```

`lint.py` は `typst eval` でページ台帳を読み、同じスライド番号が 2 ページ以上に出ていれば溢れとして報告します。

```console
$ python3 lint.py examples/overflow.typ --root .
slide 2: 2ページに溢れています (p.2-3)
```

終了コードは、問題なしが 0、問題ありが 1、コンパイルエラーが 2 です。

## 使い方

必要なもの: Typst 0.15 以降、Python 3.9 以降 (標準ライブラリだけ)。

### 溢れの検査

1. `ledger.typ` をテーマから import し、フッターで `page-ledger(スライド番号)` を呼ぶ
   (例: [examples/theme.typ](examples/theme.typ))
2. `python3 lint.py main.typ` を実行する

テーマが入力ファイルより上の階層にある時は、`typst` と同じく `--root` を渡します。

### 箇条書きの孤立行の検査 (任意)

`--orphan` を付けると、箇条書きの最終行が数文字だけの項目も報告します。

1. テーマで `#show: probe-if-requested` を掛ける。印は `--input probe=1` の時だけ入るので、普段の PDF は変わりません
2. `python3 lint.py main.typ --orphan --body-size 22 --min-chars 4`

- `--body-size` は本文の文字サイズ (pt) で、最終行の長さを文字数に換算するのに使います
- 子の箇条書きを持つ項目は検査しません
- 0 幅の印でも改行位置が 1 文字ずれることがあります (両端揃えやフォントによる)。そのため、この検査は目安です

### AI エージェントの hook

このリポジトリをプロジェクトの直下に `typst-slide-lint/` として置く (git submodule など) 前提の設定例です。
パスと検査する `.typ` は環境に合わせて書き換えてください。

| | 設定例 | 置き場所 |
|---|---|---|
| Claude Code | [hooks/claude/settings.json](hooks/claude/settings.json) | `.claude/settings.json` |
| Codex CLI | [hooks/codex/hooks.json](hooks/codex/hooks.json) | `.codex/hooks.json` |

`hooks/slide_lint_hook.py` は、`.typ` を編集したツール呼び出し (Claude Code の `Edit`・`MultiEdit`・`Write`、
Codex の `apply_patch`、両方の `Bash`) の後にだけ `lint.py` を走らせ、問題があれば
`hookSpecificOutput.additionalContext` として AI に返します。`hooks/slide_lint_hook.py` の後ろに書いた引数は、そのまま `lint.py` に渡ります。

- `Bash` はコマンドの文字列に `.typ` が含まれるかだけを見ています。読むだけのコマンドでも走りますが、問題が無ければ何も返しません
- Codex のプロジェクトの hook は、プロジェクトと hook の両方を信頼済みにしないと読み込まれません (`/hooks`)

## テスト

```console
python3 -m unittest discover tests
```

例のスライドはフォントに Noto Sans CJK JP を使います。

## ライセンス

[MIT](LICENSE)
