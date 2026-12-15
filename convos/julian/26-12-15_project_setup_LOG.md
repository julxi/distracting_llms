# LOG: Project setup

C: (transcribed from chat) Can you setup the epistemic memory system

---

26-12-15, 09:57, Claude Opus 5.5 — *template setup and interview*; I have read CLAUDE.md, the template README with its setup checklist, docs/HOW_TO_USE.md, and the demo SUMMARY; not the other files in docs/ in full

**Interview.** I asked four multiple-choice questions. Only the first answer was typed by the user. The other three are options the user selected, so their wording is mine.

1. What is the project about? (The options were guesses from the folder name; the user wrote their own answer.)
    C: (transcribed from chat) Robustness but wrt to "bad behaviour" for example instrumental convergence behaviour. Also maybe others that a literary research might bring up
2. Who is on the team?
    C: (transcribed from chat) [selected option] Just me (julian)
3. Which git workflow?
    C: (transcribed from chat) [selected option] Default (Recommended)
4. Set up a private records folder now?
    C: (transcribed from chat) [selected option] Yes, set it up

**Resulting decisions**

- [decided] Topic: LLM robustness with respect to bad behaviour, with instrumental convergence as the first example; a literature review may add others.
- [assumed] My reading of that answer, which the README now reflects: the question is how distraction affects whether models show bad behaviour, as opposed to how it affects task accuracy. What counts as a distraction, and which direction of effect is expected, was not discussed.
- [decided] Team of one, folder `convos/julian/`.
- [decided] Default git workflow: agents may commit code, tests, data and result files with an `agent:` prefix. They never commit the records (everything in `convos/`, README, FUTURE_WORK, FEEDBACK, CLAUDE.md, `docs/`) and never push. Julian reviews those in the diff and commits them. CLAUDE.md already states this variant, so its rule is unchanged.
- [decided] Private-records feature enabled.

**Changes made**

- Replaced the template README with the working version built from `docs/README_SKELETON.md`.
- Deleted the demo user's folder `convos/jamie/` and `CORE.md` (its content is already contained in CLAUDE.md).
- Removed the template note from CLAUDE.md, the template's roadmap from FUTURE_WORK.md, and the example entry from FEEDBACK.md.
- Kept `docs/README_SKELETON.md`, because the checklist does not ask for its removal. Nothing depends on it any more.
- Added one entry to FEEDBACK.md about how to record multiple-choice answers.

Nothing was committed: all of these are review-carrying files.
