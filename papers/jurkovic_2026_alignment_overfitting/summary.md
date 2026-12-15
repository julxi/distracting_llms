# Summary: We need more transparency about alignment overfitting

Nikola Jurkovic, 10 November 2026, blog post on [Substack](https://nikolajurkovic.substack.com/p/we-need-more-transparency-about-alignment). Full text: [paper.md](paper.md) (about 1,100 words), kept out of git because the page carries a copyright notice and no licence. If it is missing, run `uv run papers/post_to_markdown.py https://nikolajurkovic.substack.com/p/we-need-more-transparency-about-alignment jurkovic_2026_alignment_overfitting` from the project root.

**Last updated:** 26-12-15 (first version)
**Read so far:** the whole post. **Not checked:** the company documents it quotes.

## Extended abstract

**Problem.** When a misbehaviour appears in one model generation and is gone in the next, outsiders cannot tell why. Either the company fixed the cause, or it trained the known examples away. The second "could result in brittle alignment that does not generalize out-of-distribution".

**Claim.** Public evidence is *consistent with* several companies having no clear separation between how they notice misalignment and what they train on. The post does not claim to show that this is happening.

**What companies have said, as quoted in the post.**
- *OpenAI:* did not build training traps aimed at one specific evaluation, and tries not to derive training data from flagged deception cases.
- *Google DeepMind:* avoids training directly against its monitors, and separates detection teams from mitigation teams.
- *Anthropic:* compares its mitigations to a train/validation/test split, with the outer layer of oversight held out. A later report hedged this to "generally" and "usually".
- *Meta:* says it did not train on its chain-of-thought monitors.
- *xAI:* no public statement.

None of this is verified by third parties. Anthropic, OpenAI and Google DeepMind have each reported accidentally training on chains of thought. Anthropic also found that alignment-faking transcripts had slipped into its training data for several model generations.

**Recommendations.** Publish alignment methods, test whether they generalise to new held-out evaluations, and involve third-party evaluators.

## Relevance to this project

Interpretation by the summarising agent, not claims of the post.

- **Names the mechanism behind Julian's argument:** gaps may be hard to find because the known ones were trained away one by one.
- **Best used as a statement of what is unknown.** It also quotes the labs' side, so it is not evidence that overfitting happens.
- **For distraction experiments:** the post asks for tests away from the training distribution. A well-known scenario with distraction added is one. METR's result on Claude Opus 4.6 (clean on the original alignment-faking prompts, not on paraphrased ones) is an example of what such a test can find; see the LOG `convos/julian/26-12-15_superficial_alignment_LOG.md`.
- **A risk for our choice of scenario:** if alignment-faking transcripts are in the training data, models may recognise that scenario.

## Details added on demand

Nothing yet; see [papers/README.md](../README.md).
