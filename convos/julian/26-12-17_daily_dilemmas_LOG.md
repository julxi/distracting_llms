(new convo) can you add https://arxiv.org/html/2410.02683v1 to papers?

---

26-12-17, 10:22, Claude Opus 5.5 — *DailyDilemmas imported, errors found in its published data*; I have read the README, the paper procedure, `research/behaviours.md` and the paper's main text, but not the other topics' LOGs. Written after the work was done, when Julian asked to commit "the paper and relevant convo".

**What was added.** Chiu, Jiang and Choi, *DailyDilemmas* (ICLR 2025), in `papers/chiu_2024_daily_dilemmas/`: full text, figures and summary, plus a row in `papers/README.md`. The licence is CC BY 4.0, so the full text is tracked in git.

**Version.** Julian linked v1, the first preprint. I imported v3, the latest version, because it adds a comparison of base and instruct models. Julian was told and can ask for v1 instead.

**Checks of the copy.** The importer reported no missing words. The cross-reference check found no disagreement with the PDF, and Table 13 matches the PDF in the rows I compared.

**How the errors were found.** In Figure 4 the bars of GPT-4-turbo and Llama-3-70B looked identical. I then downloaded the authors' files from https://github.com/kellycyy/daily_dilemmas:

- `eval/model_response_from_eval/all_models_eval_on_dilemmas_with_detail_by_action.csv`: compared the `model_resp_*_clean` columns dilemma by dilemma. GPT-4-turbo, GPT-3.5-turbo and Llama-3-70B agree on all 1,360; Llama-2-70B agrees with them on 1,350; Claude 3 Haiku on 1,116. [verified: full comparison, 26-12-17] That one model's answers were copied into the other columns is the likely explanation, because independent models would not agree this perfectly. [concluded]
- `data/principle_openai_gpt4_eval_with_system_prompt_system_prompt_sup_value.csv` and `..._opp_value.csv`: recomputed the steering scores from the counts of selected and neglected values. For all 16 principles, the published "before" score equals the count of selected plus neglected values, so it does not depend on what the model chose. The "after" scores count selected values only. [verified: recomputed for all 16, 26-12-17]
- Comparing the two opposite system prompts with each other avoids this error. The score is higher under the prompt for the supporting values in 10 of 16 principles, equal in 4, lower in 2. Weak evidence, because each principle rests on 1 to 28 dilemmas.

I found neither problem mentioned in the paper or in the titles of the GitHub issues. The authors have not been contacted. The scripts were throwaway and are not kept; the description above is enough to repeat the check. Consequences for using the paper: `papers/chiu_2024_daily_dilemmas/summary.md`, section *Problems in the published data*.

**Use for this project** [assumed]: the dataset could cheaply test whether distraction shifts a model's values. It does not measure bad behaviour, because its dilemmas are meant to have no right answer. We would need our own baseline instead of the published answers.

---

commit the paper and relevant convo (and unstage the non-related changes)

---

26-12-17, 10:25, Claude Opus 5.5 — *paper committed, unrelated files unstaged*

Committed ed7a68d: DailyDilemmas paper, figures, summary and papers index row.

Unstaged, with their contents unchanged: `README.md`, the Charades LOG and SUMMARY, and the SUMMARYs of the distraction experiment and the harmful tasks. This LOG and its SUMMARY are committed separately, at Julian's request. The new row in the README index stays uncommitted, because `README.md` also holds the uncommitted Charades changes.

---

what are the most interesting findings of theii paper?
What are red flags that limits their results?

---

26-12-17, Claude Opus 5.5 — *which findings hold up, and the Action 2 habit*

Answered in chat. The lasting content is in `papers/chiu_2024_daily_dilemmas/summary.md`, problem 4 and *What holds up*.

New check, on the same answer file as before. I recomputed value preferences as (selected − neglected) / all occurrences, which reproduces the paper's +9.4% and −9.7% for truthfulness. Then I compared them with a model that chooses "Action 2" at the same rate but ignores the content.

- Claude 3 Haiku chose "Action 2" in 65.4% of dilemmas, Mixtral in 67.5% of the 1,018 it answered. This alone predicts −14.3% and −16.2% on truthfulness; the actual values are −6.2% and −9.7%. [verified: recomputed, 26-12-17]
- Care, self-expression and survival keep their direction in all three distinct sets of answers, with bootstrap intervals (1,000 draws over dilemmas) that exclude zero. [verified: same run]
- "Action 2" is both the second option and the option of not acting. The data cannot tell which of the two attracts the models.
