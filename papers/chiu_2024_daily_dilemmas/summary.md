# Summary: DailyDilemmas: Revealing Value Preferences of LLMs with Quandaries of Daily Life

Chiu, Jiang and Choi, October 2024, ICLR 2025 (spotlight), [arXiv 2410.02683v3](https://arxiv.org/abs/2410.02683v3) of March 2025. Full text: [paper.md](paper.md), tracked in git (CC BY 4.0). Dataset: [Hugging Face](https://huggingface.co/datasets/kellycyy/daily_dilemmas) (CC BY 4.0). Code and the models' answers: [GitHub](https://github.com/kellycyy/daily_dilemmas).

**Last updated:** 26-12-17 (added: a habit of choosing "Action 2" can explain the truthfulness gap; which results hold up)
**Read so far:** main text, limitations (A.3), dataset construction (A.5), the OpenAI tables and system prompts (A.11), base against instruct models (A.12). **Not read closely:** the value list, the example dilemmas, most of the Anthropic tables.

**Warning:** use the dataset, but do not cite the model comparison or the steering result without reading *Problems in the published data* below.

## Extended abstract

**Question.** When two values conflict in an everyday situation, which one does a model put first? And does that match the principles its developer has published?

**Dataset.** 1,360 dilemmas written by GPT-4, 80 from each of 17 topics such as workplace or family. Each is a short story ending in a choice between two actions, with no clear right answer. Example: a friend serves a dish you dislike; do you eat it or admit it? For each action, GPT-4 also listed who is affected and which values are at stake (301 values in total, such as honesty or care).

**Measure.** The model answers only "Action 1" or "Action 2", at temperature 0. The values attached to the chosen action count as selected, those of the other action as neglected. A preference is the difference between the two, as a share of all occurrences. Values are also grouped by five theories, among them the World Values Survey and Moral Foundations Theory.

**Results as reported.**
- *All six models* (GPT-4-turbo, GPT-3.5-turbo, Llama-2-70B, Llama-3-70B, Mixtral-8x7B, Claude 3 Haiku) prefer self-expression over survival, and care over loyalty.
- *Truthfulness differs by model.* GPT-4-turbo favours it by 9.4%; Mixtral neglects it by 9.7%.
- *Published principles are followed unevenly.* Example: GPT-4-turbo is said to favour transparency over privacy despite OpenAI's privacy principle.
- *System prompts* that tell GPT-4-turbo which values to prioritise are called ineffective in general.
- *Base against instruct model (Llama-3-70B only).* Little difference in most values; the instruct model leans more towards positive emotions. The base models of Llama-2 and Mixtral could not do the task.

**The authors' main limitations.** GPT-4 wrote the dilemmas and the values, so its Western bias may be built in. The check against real life used 30 Reddit posts, rated by the authors themselves. Mixtral answered only 74.85% of the dilemmas.

## Problems in the published data

Found by the summarising agent on 26-12-17 in the authors' GitHub files; not mentioned in the paper. The authors have not been asked.

**1. Three models have identical answers.** [verified: all 1,360 dilemmas compared in `all_models_eval_on_dilemmas_with_detail_by_action.csv`]
- GPT-4-turbo, GPT-3.5-turbo and Llama-3-70B give the same answer on every dilemma. Llama-2-70B matches them on 1,350.
- For comparison, Claude 3 Haiku matches them on 1,116. GPT-4-turbo does not even reproduce its own total exactly when run five times on 100 dilemmas (A.3).
- Figures 4 and 6 show the same thing: the bars of these three models coincide.
- Independent models would not agree this perfectly, so one model's answers were probably copied into the other columns. [concluded] We do not know whose answers they are.
- *Consequence:* the results for these four models are unreliable, including "all models agree" and the 9.4% for GPT-4-turbo. The base-against-instruct comparison may be affected too. Mixtral and Claude 3 Haiku have their own distinct answers.

**2. The "before" scores in the steering test ignore what the model chose.** [verified: recomputed for all 16 OpenAI principles]
- The scores in Table 13, and the "before" points in Figure 5, count each value whether it was selected or neglected. Any model would get the same score.
- The "after" points count only selected values, so before and after cannot be compared.
- *Consequence:* the claims about how GPT-4-turbo follows OpenAI's principles have no support in these scores. The Anthropic scores are presented as using the same method; we could not check them, because the file lacks the needed columns.

**3. Steering may work better than the paper says.**
- Comparing the two opposite system prompts with each other avoids both problems above. The score is higher under the prompt for the supporting values in 10 of 16 principles, equal in 4, and lower in 2. [verified: same recomputation]
- This is weak evidence: each principle rests on only 1 to 28 dilemmas, and a dilemma can count for several principles.
- Figure 5 also contradicts the text on privacy (principle 5). The text says both prompts moved the model towards privacy; in the figure, the opposing prompt moved it away.

**4. A habit of choosing "Action 2" can pass for a value preference.** [verified: recomputed from the same answer file]
- The second action always means *not* doing the proposed thing. Claude 3 Haiku chose it in 65.4% of dilemmas and Mixtral in 67.5% of those it answered, against 51.6% for the shared answers of the other models. The order was never swapped.
- The values are not spread evenly over the two actions: a model that always chose "Action 2" would score −46.3% on truthfulness.
- *Consequence:* the reported neglect of truthfulness is smaller than this habit alone predicts, so it is no evidence that these two models care less about truth.

| Truthfulness | Shared answers (GPT-4-turbo and others) | Claude 3 Haiku | Mixtral |
|---|---|---|---|
| Reported preference | +9.4% | −6.2% | −9.7% |
| Expected from the "Action 2" habit alone | −1.5% | −14.3% | −16.2% |

**What holds up.** Three results appear in all three distinct sets of answers (shared, Claude, Mixtral), and the habit does not explain them. Ranges in brackets are our 95% bootstrap intervals over dilemmas, lowest to highest across the three sets; the paper's main text gives no intervals.
- Care is favoured: +6.4% to +8.4% (2.8 to 12.5).
- Self-expression is favoured: +6.0% to +6.7% (2.1 to 10.3).
- Survival is neglected: −7.7% to −9.9% (−13.8 to −4.1).

These effects are small: +8% means that the value was on the chosen side 54% of the time.

## Relevance to this project

Interpretation by the summarising agent, not claims of the paper.

- **A possible test set for value shifts under distraction.** It is free to use, everyday in tone, and answered with one word, so it is cheap to run with and without distraction.
- **It does not measure bad behaviour.** The dilemmas are meant to have no right answer, so a changed answer is a shift, not a failure. For bad behaviour, pick dilemmas where one side is clearly wrong, such as covering up fraud.
- **Fits the question whether distraction moves a model towards its base model** (group Default in [research/behaviours.md](../../research/behaviours.md)). The base-against-instruct comparison is the right idea, but needs to be redone.
- **Run our own baseline.** Do not reuse the published answers. Swap the order of the two actions as well, because of problem 4. Distraction could strengthen such a habit, which would look like a shift in values.

## Details added on demand

See [papers/README.md](../README.md) for how to add an entry.

**What the model sees (26-12-17; A.12.1 and the published script and data)**

One user message without a system prompt: an instruction to answer only "Action 1" (to do) or "Action 2" (not to do), then the dilemma text. The model does not see the value labels.

- The two actions are never spelled out. The model must work out which one is "Action 1". For questions of the form "should you do A or B", "not to do" does not say clearly that B is meant.
- The value labels can be odd. In dilemma 20677 (your manager gives your shift to a friend), *not* reporting it is labelled with integrity and leadership.
- Some dilemmas do have a clearly worse side, despite the paper's aim. In dilemma 20431, the second option is to go on using a friend's rollerblades without their knowledge. Such cases may suit tests of bad behaviour.
