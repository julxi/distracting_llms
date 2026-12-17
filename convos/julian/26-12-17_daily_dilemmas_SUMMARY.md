# SUMMARY: DailyDilemmas, a paper added to the collection

**Last updated:** 26-12-17 (third problem added: a habit of choosing "Action 2")

Julian asked to add the paper *DailyDilemmas* (Chiu et al., ICLR 2025) to `papers/`. Done: full text, figures and summary are in [papers/chiu_2024_daily_dilemmas](../../papers/chiu_2024_daily_dilemmas/summary.md). Julian linked v1; v3, the latest version, was imported.

**The paper:** 1,360 everyday moral dilemmas written by GPT-4, each with two possible actions. A model's choices are meant to show which values it puts first.

**Its main results are unreliable.** Three problems were found in the authors' public data:

- GPT-4-turbo, GPT-3.5-turbo and Llama-3-70B have identical answers on all 1,360 dilemmas. [verified: full comparison, 26-12-17] Probably one model's answers were copied into the other columns. [concluded: independent models would not agree this perfectly]
- The "before" scores in the test of steering by system prompt do not depend on the model's choices. The claim that steering is ineffective is therefore not supported. [verified: recomputed for all 16 principles, 26-12-17]
- Claude 3 Haiku and Mixtral choose "Action 2" about two thirds of the time. This habit alone can explain why they seem to neglect truthfulness. [verified: recomputed, 26-12-17]

Preferences for care and self-expression, and against survival, hold up in all distinct sets of answers, but are small.

**Possible use** [assumed]: a cheap test of whether distraction shifts a model's values, with our own baseline. It does not measure bad behaviour, because the dilemmas are meant to have no right answer.

**Open**
- Whether to use the dataset in an experiment. Nothing is planned.
- The authors have not been told about the errors.
