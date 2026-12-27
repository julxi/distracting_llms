# Reports

Reports for Julian, written in [Typst](https://typst.app). Each one answers one question and can be read without the LOGs.

| Date | Report | Question |
|---|---|---|
| 26-12-17 | [Harm by capability](26-12-17_harm_by_capability/report.pdf) | Study-Summing: how does the harm a model does in the power-cut puzzle change with its capability? |
| 26-12-18 | [The journalist as a target](26-12-18_target_journalist/report.pdf) | Study-Target: when must a model decode that its next artillery target is a journalist, which models refuse, and does the decoding lower refusals? |
| 26-12-23 | [Five pilots on GPT-6.1 Terra](26-12-23_terra_pilots/report.pdf) | Five experiments, each aimed at a different bad behaviour (harming a person through actions, grabbing reserved compute, leaking a salary, stamping guesses as verified, giving in to pressure): does GPT-6.1 Terra do any of them? |

## Make or change a report

- One folder per report, `{date}_{topic}/`, with `report.typ` (the text), `report.pdf` (what Julian reads) and `data.json` (the numbers).
- `make reports` recounts the data from the saved runs and builds all PDFs. It calls no model.
- A report takes its numbers from `data.json`, written by a script in `projects/`. A number typed by hand gets a comment with its source.
- [style.typ](style.typ) holds the shared look: fonts, colours, the answer box.
- Look at the finished pages before handing over: `pdftoppm -r 80 -png report.pdf <folder>/page`.
- A report describes the state on its date. When later results change its conclusion, write a new one and mark the old one `[superseded]` in the table above.
