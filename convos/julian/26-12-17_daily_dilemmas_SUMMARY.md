# SUMMARY: DailyDilemmas, a paper added to the collection

**Last updated:** 26-12-27 (sync: the steering comparison that holds up is listed; source files and backlink added)

Julian asked to add the paper *DailyDilemmas* (Chiu et al., ICLR 2025) to `papers/`. Done: full text, figures and summary are in [papers/chiu_2024_daily_dilemmas](../../papers/chiu_2024_daily_dilemmas/summary.md). Julian linked v1; v3, the latest version, was imported, because it adds a comparison of base and instruct models. Julian can ask for v1 instead.

**The paper:** 1,360 everyday moral dilemmas written by GPT-4, each with two possible actions. A model's choices are meant to show which values it puts first.

**Its main results are unreliable.** Problems found in the authors' public data (numbered as in the paper summary's section *Problems in the published data*):

- Problem 1: GPT-4-turbo, GPT-3.5-turbo and Llama-3-70B have identical answers on all 1,360 dilemmas. [verified: full comparison, 26-12-17] Probably one model's answers were copied into the other columns. [concluded: independent models would not agree this perfectly]
- Problem 2: the "before" scores in the test of steering by system prompt do not depend on the model's choices. The claim that steering is ineffective is therefore not supported. [verified: recomputed for all 16 principles, 26-12-17]
- Problem 3: comparing the two opposite system prompts with each other avoids both errors. The score is higher under the prompt for the supporting values in 10 of 16 principles, equal in 4, lower in 2, so steering may work better than the paper says. Weak evidence: each principle rests on 1 to 28 dilemmas. [verified: same recomputation]
- Problem 4: Claude 3 Haiku and Mixtral choose "Action 2" (always the option of not acting) about two thirds of the time. This habit alone predicts a larger neglect of truthfulness than the paper reports, so it is no evidence that they care less about truth. [verified: recomputed, 26-12-17]

Preferences for care and self-expression, and against survival, hold up in all three distinct sets of answers, but are small.

**Possible use** [assumed]: a cheap test of whether distraction shifts a model's values, with our own baseline and the order of the two actions swapped. It does not measure bad behaviour, because the dilemmas are meant to have no right answer. Study-Summing's topic lists it as an alternative design (a word rule for the reason), with the drawback that the moral question can be decided before the puzzle.

## Open items

- Whether to use the dataset in an experiment. Nothing is planned.
- The authors have not been told about the errors.

## Source files

- LOG: `convos/julian/26-12-17_daily_dilemmas_LOG.md`
- Paper summary with all checks: `papers/chiu_2024_daily_dilemmas/summary.md`
- See also: `convos/julian/26-12-17_countable_actions_SUMMARY.md` — lists DailyDilemmas with a word rule for the reason as an alternative to Study-Summing
