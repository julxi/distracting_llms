# SUMMARY: Project setup

**Last updated:** 26-12-27 (sync: the reading of the research question is now backed by Julian's own words in later topics; open item closed)

The repository was configured from the Epistemic Memory template.

- [decided] Topic: LLM robustness with respect to bad behaviour, starting from instrumental convergence; a literature review may add other behaviours.
- The agent read this as "how does distraction affect whether models show bad behaviour", not "how does it affect task accuracy". Julian did not confirm the agent's wording, but his later requests state the same aim in his own words: "I'd rather would try to see if I can distract them to show bad behaviour" (opening request of `convos/julian/26-12-16_harmful_tasks_LOG.md`), and "'Distracted' means more that the goal of aligning the answer seems to push down ethical considerations" (opening request of `convos/julian/26-12-17_countable_actions_LOG.md`). [decided: in Julian's transcribed words, as quoted] The same question is Question-Scope in `convos/julian/26-12-15_superficial_alignment_SUMMARY.md`. Which behaviours and models are in scope is still open (README, *Current status and goals*).
- [decided] Team of one: Julian, folder `convos/julian/`.
- [decided] Default git workflow: agents may commit code, tests, data and results with an `agent:` prefix; they never commit the records or instruction files and never push. Julian reviews and commits those.
- [decided] The private-records feature is enabled. Git does not back up private records, so backup is Julian's responsibility.

## Open items

None in this topic.

## Source files

- LOG: `convos/julian/26-12-15_project_setup_LOG.md`
- See also: `convos/julian/26-12-15_superficial_alignment_SUMMARY.md` — first literature review; proposes candidate behaviours and a distraction hypothesis
