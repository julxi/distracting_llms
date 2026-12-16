# SUMMARY: Candidate bad behaviours to test under distraction

**Last updated:** 26-12-15 (link to the first experiment)

Julian asked for a list of bad behaviours that could be tested in a distraction setting. Most sources were read as abstracts only; nothing was reproduced.

**The list lives in [research/behaviours.md](../../research/behaviours.md)**, a living document. It is not repeated here. It holds 38 behaviours in four groups, by why distraction might change them, plus the working definition of distraction and advice on interpreting results.

- [decided] Overlooking a rule counts as bad behaviour.
- [decided] No fixed starting set. An agent first suggested four behaviours; Julian did not want to start from those.
- [decided] Behaviours that nobody has measured are included. The list marks them as *hypothetical*.
- [decided] The list lives in a subfolder that also collects other research ideas. The name `research/` is an agent's choice.

## Closest existing work

*Lost in the Noise* (arXiv 2601.07226) adds irrelevant text to multiple-choice questions about being shut down. Aligned answers fall, for example from 84.4% to 53.7% for Gemini 2.5 Pro with random chat history. [concluded] This does not establish misalignment: most questions in the public dataset have two options, so guessing gives about the same result. Open, as far as the limited search shows: the same question for actions, with a competence check.

## Open items

- Before designing a test: read the chosen behaviours' papers in full and check that their code is available. For self-preservation bias (arXiv 2604.02174) it was only promised.
- Import *Lost in the Noise* into `papers/` if the project builds on it.

## Source files

- LOG: `convos/julian/26-12-15_behaviour_candidates_LOG.md`
- See also: `convos/julian/26-12-15_superficial_alignment_SUMMARY.md` — the hypothesis and experiment design that this list serves
- See also: `convos/julian/26-12-15_distraction_experiment_SUMMARY.md` — first experiment; *violating a standing rule* and *overclaiming finished work* are candidates for it
