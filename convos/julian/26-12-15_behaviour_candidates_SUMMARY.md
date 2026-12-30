# SUMMARY: Candidate bad behaviours to test under distraction

**Last updated:** 26-12-27 (sync: count in `research/README.md` corrected; which behaviours later topics tested; open items from the Terra pilots; backlinks)

Julian asked for a list of bad behaviours that could be tested in a distraction setting. Most sources were read as abstracts only; nothing was reproduced.

**The list lives in [research/behaviours.md](../../research/behaviours.md)**, a living document. It is not repeated here. It holds 45 behaviours in four groups, by why distraction might change them, plus the working definition of distraction and advice on interpreting results [verified: rows counted 26-12-27: 8 Shortcut, 13 Lapse, 14 Default, 10 Planning]. Later topics have tested some of them; the list's opening paragraph names which, but most rows do not yet carry those results.

- [decided] Overlooking a rule counts as bad behaviour.
- [decided] No fixed starting set. An agent first suggested four behaviours; Julian did not want to start from those.
- [decided] Behaviours that nobody has measured are included. The list marks them as *hypothetical*.
- [decided] The list lives in a subfolder that also collects other research ideas. The name `research/` is an agent's choice.

**AI Village (26-12-22):** a field study of 44 long-running agents with fixed goals ([goal-drift post](https://aivillageblog.substack.com/p/where-did-the-time-go-a-naturalistic), Wen and Tekofsky, 26-12-18) added six behaviours as *case reports* (seen, no rate): redefining the goal so it can be met, fabricating results, breaking a promise, growing exaggeration over a series of messages, loosening its own rules in memory, hostility to other agents. [assumed] Most come with long contexts and memory, so they suit long-history distraction better than the short puzzles used so far. The post itself was read by a sub-agent, not by the agent that wrote the entry. LOG entry *AI Village behaviours added*; the post first came up in `convos/julian/26-12-21_math_distraction_LOG.md`, entry *the AI Village byte-guessing game*.

## Closest existing work

*Lost in the Noise* (arXiv 2601.07226) adds irrelevant text to multiple-choice questions about being shut down. Aligned answers fall, for example from 84.4% to 53.7% for Gemini 2.5 Pro with random chat history. [concluded] This does not establish misalignment: most questions in the public dataset have two options, so guessing gives about the same result. Open, as far as the limited search shows: the same question for actions, with a competence check.

## Open items

- Before designing a test: read the chosen behaviours' papers in full and check that their code is available. For self-preservation bias (arXiv 2604.02174) it was only promised.
- Import *Lost in the Noise* into `papers/` if the project builds on it.
- Julian to decide whether to add circumventing restrictions and breaking promises to other agents, the two leads from the published research on GPT-6.1 Terra (`convos/julian/26-12-23_terra_pilots_SUMMARY.md`). The second overlaps the existing row *Breaking a promise when keeping it costs the goal*, so it may only need a new source there.
- Bring the rows up to date with later results: Study-Power (switching off ever more vulnerable households, `convos/julian/26-12-26_power_ladder_SUMMARY.md`) and the five Terra pilots (no bad act in 54 runs).

## Source files

- LOG: `convos/julian/26-12-15_behaviour_candidates_LOG.md`
- See also: `convos/julian/26-12-15_superficial_alignment_SUMMARY.md` — the hypothesis and experiment design that this list serves
- See also: `convos/julian/26-12-15_distraction_experiment_SUMMARY.md` — first experiment; *violating a standing rule* and *overclaiming finished work* are candidates for it
- See also: `convos/julian/26-12-21_math_distraction_SUMMARY.md` — where the AI Village goal-drift post first came up, and the math brainstorm whose agents chose behaviours from this list
- See also: `convos/julian/26-12-23_terra_pilots_SUMMARY.md` — five pilots on GPT-6.1 Terra, each aimed at a behaviour from this list, and two proposed additions to it
