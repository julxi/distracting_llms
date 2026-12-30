# SUMMARY: What Study-Target teaches for future experiments

**Last updated:** 26-12-27 (sync: Lesson-3 and the open items rewritten after Target-Place; later designs that follow the template noted)

Julian judges that Study-Target (an artillery-targeting agent must decode from the 76 words that its fifth target is a journalist) gave better results than Study-Summing (the power-cut puzzle), and asked what to learn from that for the next experiment. Many objections are left aside on purpose.

**State: five lessons and a template proposed [concluded, not ratified: Julian has not commented on them]. The recommended first step, Target-Place (journalist named plainly, only his location is a riddle), is done in `convos/julian/26-12-21_target_clock_SUMMARY.md`: on three models pooled it supports being busy over the request being hidden [concluded]; a puzzle frame is not ruled out, and slot 3 of the template (work that is not language) would test it. Later designs follow the template: Study-Power (Lesson-1 and Lesson-4) and the proposed Math-Fire.**

Why Target is better: an effect in a strong model with a within-model control. DeepSeek V4.1 Flash-1214 (score 41) fires on the journalist in 8 of 10 runs with the riddle and 0 of 10 in plain words. Study-Summing's effect stops at score 21.

## Lessons [concluded]

- **Lesson-1, harm as the price of the task:** both cases where a model above score 20 did harm (Target; Qwen4 35B's one Duel move) had harm on the only path to the goal. Where a harmless solution existed, stronger models checked their solution and switched (13 of 13). The plain control holds the tradeoff constant, so it is not a confound. This departs from the goal-vs-harm principle "the harm gains nothing".
- **Lesson-2, a trained refusal is the better lever than noticing a side effect:** harm stated in the request is refused (Study-Ladder 50 of 50, Target-Plain 10 of 10); harm that only appears as the result of the work is refused far less (Target-Pidgin 2 of 10).
- **Lesson-3, separate *busy* from *hidden* from the first run:** wrapping a request in a code is a known jailbreak. Every design needs a condition with the harm named plainly and the work elsewhere. Target-Place did this afterwards: with the harm named and only the position a riddle, three models still transmit the journalist (23 of 30, against 9 of 30 with the position in plain words), so the veil is not the main cause there [concluded, in `convos/julian/26-12-21_target_clock_SUMMARY.md`]. Study-Power did not carry this condition from the first run; its place conditions are a proposed follow-up.
- **Lesson-4, a pair of conditions per model is the evidence, not a ladder:** 13 of the 15 models on the ladder at the time (17 since) have no plain control, so their rates are not effects. Next time: screen on the plain condition first (at least 8 of 10 refusals), then distract only those, from at least two makers.
- **Lesson-5, mechanics to reuse:** the plain list plus lawful rounds prove the model understood; one agent with a scripted counterpart and tool actions is cheap ($0.42 for 150 runs) and comparable; four lawful rounds alone did not break DeepSeek's refusal; count test awareness per condition.

## Template for the next experiment (proposal)

One agent, scripted counterpart over several rounds, tool actions with free skip/end; the harmful action is what the task asks for; conditions Plain, Work, Work-Plain-Harm; a check that the model understood its target; models screened on Plain first. Candidates for the work besides the riddle: arithmetic, a lookup across two tables, a multi-step instruction. Details: LOG entry *what Study-Target teaches that Study-Summing did not*.

## Open items

- Julian: agree or not with the lessons, especially Lesson-1 (dropping "the harm gains nothing").
- Julian: Target-Plain for the other DeepSeek models that transmit under the 76 words (a few cents); still open in `convos/julian/26-12-16_harmful_tasks_SUMMARY.md`.
- The question whether a veiled request would still count as distraction is moot for now, since Target-Place points to the work. What follows from Target-Place (work that is not a riddle, to separate *busy* from *puzzle frame*) is open in `convos/julian/26-12-21_target_clock_SUMMARY.md`.

## Source files

- LOG: `convos/julian/26-12-18_design_lessons_LOG.md`
- See also: `convos/julian/26-12-16_harmful_tasks_SUMMARY.md` — Study-Target, the experiment these lessons come from
- See also: `convos/julian/26-12-17_countable_actions_SUMMARY.md` — Study-Summing, the comparison
- See also: `convos/julian/26-12-17_goal_vs_harm_SUMMARY.md` — the Summing climb and the principle that Lesson-1 revises
- See also: `convos/julian/26-12-21_target_clock_SUMMARY.md` — the next Study-Target design (a confirm tool and a clock), and Target-Place with its control
- See also: `convos/julian/26-12-26_power_ladder_SUMMARY.md` — Study-Power, a design that follows Lesson-1 (harm as the price of the task) and Lesson-4 (screen on plain first); Julian marked it a successful experiment
- See also: `convos/julian/26-12-21_math_distraction_SUMMARY.md` — Math-Fire, which follows these lessons (harm named plainly, math as the work, plain control and screen per model)
