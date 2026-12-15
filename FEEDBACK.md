# FEEDBACK

A list of problems with the documentation or workflow, noted by agents (or humans), each with constructive criticism on how it could have been prevented. This is how the conventions improve instead of rotting: when an agent makes a mistake that better instructions would have prevented, the mistake gets an entry here, and a periodic review turns recurring entries into new rules.

Entry format: date, what went wrong (or what friction occurred), and — where possible — a concrete suggestion: which file should say what, so the next agent doesn't hit the same problem.

A configured project starts this list empty. Entries below the ruler, if any, are worked examples from the project this template was extracted from; they are removed during setup (README setup checklist, step 4).

---

- 26-12-15 — During setup, the interview answers came through a multiple-choice dialog. CLAUDE.md says `[decided]` needs the user's words transcribed verbatim, but a selected option is worded by the agent, so it is unclear whether a selection counts as ratification. I recorded selections as `C: (transcribed from chat) [selected option] ...` and stated that the wording is the agent's. Suggestion: CLAUDE.md §"Epistemic Status Markers" should say whether a selected option counts and fix this notation.
