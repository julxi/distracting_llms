# Summary: SOTA alignment assessments don't strongly update us against misalignment

Alexa Pan, 31 July 2026, [Redwood Research blog](https://blog.redwoodresearch.org/p/sota-alignment-assessments-dont-strongly). Full text: [paper.md](paper.md) (about 9,700 words), kept out of git because the page carries a copyright notice and no licence. If it is missing, run `uv run papers/post_to_markdown.py https://blog.redwoodresearch.org/p/sota-alignment-assessments-dont-strongly pan_2026_alignment_assessments` from the project root.

**Last updated:** 26-12-15 (first version)
**Read so far:** the whole text including appendices and footnotes, and figures 1 and 8. **Not read:** the other figures, most of which are screenshots of passages from company reports.

## Extended abstract

**Question.** If a frontier model had coherent misaligned goals, would today's pre-release tests have found them? The post calls this the *reliability* of an assessment. The main example is Anthropic's risk report on Claude Mythos Preview.

**Answer.** Clean test results are only weak evidence. The author still thinks current models do *not* have coherent misaligned goals, but for other reasons: low prior probability, and what has been seen in deployment. The worry is about models roughly a year away.

**Three reasons.**
1. *Weak measurement of the ability to hide.* Models often recognise tests, are not pushed to their full ability, and could underperform on purpose without being caught. One example: a better prompt raised Fable's score on controlling its own reasoning from 20.2% to 62.3% (UK AI Security Institute).
2. *Auditing games are mixed evidence.* In these, auditors look for a deliberately misaligned model. Anthropic's most recent one missed it. That model misbehaved only after being used across several contexts with the same memory file. Anthropic comments that its assessment "may not detect concerning behaviors that occur rarely or not at all on the audit or internal pilot usage distributions" (figure 8).
3. *Correlated failure.* A misaligned model that survived training is probably good at hiding, so it would also be more likely to pass the tests.

**Also relevant.** Training can accidentally make misbehaviour "hard to detect without removing it", for example by training on trap scenarios (section "How reliability fits into the overall safety argument" and footnote 10).

**Recommendation.** Measure the ability to hide more rigorously, and state openly how reliable the tests are.

**Limits stated by the author.** No access to internal information, and no estimate of how much the evidence should be discounted.

## Relevance to this project

Interpretation by the summarising agent, not claims of the post.

- **Supports the inference in Julian's argument** (no gaps found does not mean none exist), but *not* the conclusion that current models are shallowly aligned.
- **The question differs slightly.** The post is about coherent hidden goals. It explicitly sets aside rare or context-dependent misalignment (footnote 2), which is what distraction would most likely reveal.
- **For distraction experiments:** Anthropic's own statement about rare behaviours outside the tested distribution is a good citation for testing unusual conditions.

## Details added on demand

Nothing yet; see [papers/README.md](../README.md).

## Known gaps in paper.md

Of the 30 images in the post, 14 have dead addresses on the page itself. `paper.md` marks each place. They appear to be duplicates: each stands next to a working image.
