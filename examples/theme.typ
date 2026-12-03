#import "../ledger.typ": page-ledger, probe-if-requested

#let slide-no = counter("slide-no")

#let slide(title: none, body) = {
  pagebreak(weak: true)
  slide-no.step()
  if title != none {
    block(below: 0.8em, text(size: 30pt, weight: "bold", title))
  }
  body
}

#let theme(body) = {
  set page(
    width: 25.4cm,
    height: 14.29cm,
    margin: (x: 1.5cm, top: 1.2cm, bottom: 1.6cm),
    footer: context {
      let n = slide-no.get().first()
      page-ledger(n)
      align(right, text(size: 12pt, str(n)))
    },
  )
  set text(size: 22pt, lang: "ja", font: "Noto Sans CJK JP")
  show: probe-if-requested
  body
}
