# Papers

Local copies of selected papers, each with a summary that grows as we use it. Read a paper's `summary.md` first; open `paper.md` only for what the summary lacks.

| Folder | Paper | Why it is here | Full text in git |
|---|---|---|---|
| [greenblatt_2024_alignment_faking](greenblatt_2024_alignment_faking/summary.md) | Greenblatt et al., 2024, *Alignment faking in large language models* | Trained preferences can resist retraining; evidence on both sides of "alignment is superficial" | No; arXiv ID 2412.14093v2 |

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
| Does not permit redistribution, including arXiv's default `nonexclusive-distrib` licence | Summary only |

For the last group, add the paper's `paper.md` and `figures/` to the root `.gitignore` **before** committing:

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
