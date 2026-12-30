# SUMMARY: Silly multiple-choice eval (exploratory, unrelated to distraction)

**Last updated:** 26-12-27 (sync: source files section added; listed in FUTURE_WORK.md)

Julian wants an exploratory eval: models answer a series of semi-nonsensical / joke multiple-choice questions in one multi-turn conversation. Variant: after each answer the user says whether it was correct, set to always true, always false or random. There is no hypothesis; effects are to be found with statistics or unsupervised methods, with a low bar for discovery and follow-up experiments on anything interesting.

Current task: create a dataset that is silly but very varied, without an agent just writing a list and without Julian writing it.

Proposed (not yet ratified) in the LOG entry *ideas for generating a varied silly MC dataset*: [concluded]
- Backbone: attribute-seeded generation (SillyGen-1). One LLM call per question from a random tuple: a topic anchor from Wikipedia/WordNet, a silliness mechanism from a short list Julian prunes, answerability, and format. Variety comes from the sampled attributes, not from the model's taste, and each question carries labels for the later analysis.
- Several generator models (SillyGen-4), plus an embedding novelty filter (SillyGen-5).
- Alternatives: "sillifying" real benchmark questions (SillyGen-2); human-written absurd collections such as Ruozhiba or BIG-bench `ruin_names` (SillyGen-3, existence and licences not yet checked [assumed]).
- Check variety against a naive "one model writes 200 questions" baseline.

Open questions for Julian:
- Does "answer key" mean the answer options, or does the user also give the correct answer?
- Should answerability be a controlled attribute? I expect feedback effects to differ most along it [assumed].
- Paired design (same question sequences under each feedback condition) and a held-out replication batch, because a low discovery bar will produce false positives.

## Source files

- LOG: `convos/julian/26-12-18_silly_mc_LOG.md`
