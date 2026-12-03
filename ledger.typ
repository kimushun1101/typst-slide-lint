// ページ台帳: フッターから呼んで「このページは何枚目のスライドか」を記録する
#let page-ledger(slide) = context [#metadata((page: here().page(), slide: slide)) <page-ledger>]

// 箇条書きの項目の前後に 0 幅の印を置く。検査のときだけ有効にする
// (印で改行位置が変わることがあるため)
#let _mark(kind) = box[#metadata(kind) <item-probe>]

#let item-probe(body) = {
  show list.item: it => {
    // 子の箇条書きを持つ項目は印を置かない (end の印が独立した行を作るため)
    let parent = it.body.has("children") and it.body.children.any(c => c.func() == list.item)
    if parent or (it.has("label") and it.label == <probed>) {
      it
    } else {
      [#list.item(_mark("start") + it.body + _mark("end")) <probed>]
    }
  }
  body
}

// `--input probe=1` のときだけ item-probe を掛ける
#let probe-if-requested(body) = if "probe" in sys.inputs { item-probe(body) } else { body }
