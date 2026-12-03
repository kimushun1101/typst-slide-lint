#import "theme.typ": *
#show: theme

#slide(title: [収まるスライド])[
  - 一つ目の項目
  - 二つ目の項目
]

#slide(title: [溢れるスライド])[
  #for i in range(1, 12) [
    - #i 番目の項目
  ]
]

#slide(title: [最後のスライド])[
  - おわり
]
