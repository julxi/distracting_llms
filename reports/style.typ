// Shared look of all reports. Uses only fonts that come with Typst, so a report looks the same on every machine.
// Use:  #import "../style.typ": *   then   #show: report.with(title: "...", date: "26-12-17", author: "...")

#let ink = rgb("#191919")
#let muted = rgb("#666666")
#let grid-line = rgb("#e7e7e7")
#let axis-line = rgb("#c2c2c2")
#let series = (rgb("#257de0"), rgb("#f47230")) // in this order; tested for colour blindness as a pair

#let report(title: none, date: none, author: none, body) = {
  set document(title: title)
  set page(
    paper: "a4",
    margin: (x: 2.5cm, top: 2.4cm, bottom: 2.2cm),
    footer: context align(center, text(8.5pt, fill: muted, counter(page).display("1 / 1", both: true))),
  )
  set text(font: "Libertinus Serif", size: 10.5pt, fill: ink, lang: "en")
  set par(justify: true, leading: 0.68em, spacing: 1.05em)
  show heading.where(level: 1): set text(13pt)
  show heading.where(level: 1): set block(above: 1.7em, below: 0.8em)
  show heading.where(level: 2): set text(11pt)
  show figure.caption: it => block(width: 100%, align(left, text(9pt, fill: muted, it)))
  set figure(gap: 0.9em)
  show figure: set block(above: 1.5em, below: 1.6em)
  show link: set text(fill: rgb("#1b64be"))
  block(below: 0.9em, text(19pt, weight: "bold", par(justify: false, leading: 0.45em, title)))
  block(below: 1.8em, text(9.5pt, fill: muted)[#date · #author])
  body
}

// The answer, for readers who stop after it.
#let answer(body) = block(width: 100%, inset: (left: 12pt, y: 3pt), stroke: (left: 2pt + series.at(0)), below: 1.5em, body)

#let prompt(body) = block(width: 100%, fill: rgb("#f6f6f6"), inset: 10pt, radius: 3pt, {
  set text(9pt)
  set par(justify: false)
  body
})
