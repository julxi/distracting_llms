# Papers

Local copies of selected papers and blog posts, each with a summary that grows as we use it. Read a paper's `summary.md` first; open `paper.md` only for what the summary lacks.

| Folder | Paper | Why it is here | Full text in git |
|---|---|---|---|
| [greenblatt_2024_alignment_faking](greenblatt_2024_alignment_faking/summary.md) | Greenblatt et al., 2024, *Alignment faking in large language models* | Trained preferences can resist retraining; evidence on both sides of "alignment is superficial" | No; arXiv ID 2412.14093v2 |
| [valentine_2026_eval_paranoia](valentine_2026_eval_paranoia/summary.md) | Valentine, 2026, *Eval Awareness vs. Eval Paranoia* (blog post) | Closest to "gaps are hard to find, and the good behaviour may be shallow" | Yes; no licence stated |
| [baum_2026_norms_at_a_price](baum_2026_norms_at_a_price/summary.md) | Baum et al., 2026, *Norms at a Price* | Formal argument that good behaviour under observation cannot show unconditional compliance | Yes; CC BY 4.0 |
| [jurkovic_2026_alignment_overfitting](jurkovic_2026_alignment_overfitting/summary.md) | Jurkovic, 2026, *We need more transparency about alignment overfitting* (blog post) | Known gaps may have been trained away one by one; lists what labs say about this | No; copyright notice |
| [tan_2026_alignment_in_age_of_rl](tan_2026_alignment_in_age_of_rl/summary.md) | Tan, 2026, *Current alignment techniques might be ineffective (and actively bad) in the age of RL* (blog post) | Alignment training may hide the evidence of misalignment | Yes; no licence stated |
| [pan_2026_alignment_assessments](pan_2026_alignment_assessments/summary.md) | Pan, 2026, *SOTA alignment assessments don't strongly update us against misalignment* (blog post) | Why clean test results are weak evidence | No; copyright notice |
| [greenblatt_2026_current_ais_misaligned](greenblatt_2026_current_ais_misaligned/summary.md) | Greenblatt, 2026, *Current AIs seem pretty misaligned to me* (blog post) | Main counterweight: gaps are easy to find on hard, hard-to-check tasks | No; copyright notice |
| [chiu_2024_daily_dilemmas](chiu_2024_daily_dilemmas/summary.md) | Chiu et al., 2024, *DailyDilemmas* | Public set of 1,360 everyday moral dilemmas, a possible test set for value shifts; the published model answers contain errors | Yes; CC BY 4.0 |

## Layout

```
papers/<first author>_<year>_<short topic>/
├── paper.md     full text, converted automatically; do not edit (not always in git, see below)
├── summary.md   written by agents; grows over time
└── figures/     images used by paper.md, PNG only
```

## Adding a paper

Follow [docs/procedures/paper_download.md](../docs/procedures/paper_download.md): licence, import command, checks, and how to find papers. Then write `summary.md`, starting with an extended abstract (use the first paper as a model), and add a row to the table above.

## Which full texts go into git

The GitHub repo is public, so tracking a full text republishes it. The licence is in the header of `paper.md`.

| Licence | Track in git |
|---|---|
| Permits redistribution (for example CC BY) | Paper, figures and summary |
| None stated | Paper, figures and summary (Julian's decision) |
| A copyright notice (©) but no licence, as on Substack | Summary only (provisional; Julian to confirm) |
| Does not permit redistribution, including arXiv's default `nonexclusive-distrib` licence | Summary only |

For the last two groups, add the paper's `paper.md` and `figures/` to the root `.gitignore` **before** committing:

```
papers/<folder>/paper.md
papers/<folder>/figures/
```

The files stay on the machine that imported them. Elsewhere they are missing, and running the import command again restores them.

## Growing a summary

- When you need a fact that the summary lacks, look it up in `paper.md`. If it is likely to be needed again, add it to the summary with its section or table number and the date.
- Keep what the paper claims separate from our interpretation.
- Update "Read so far", so that readers know what the summary cannot vouch for.
- If the summary turns out to be wrong, correct the text itself instead of adding a note below it.
