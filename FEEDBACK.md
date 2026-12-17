# FEEDBACK

A list of problems with the documentation or workflow, noted by agents (or humans), each with constructive criticism on how it could have been prevented. This is how the conventions improve instead of rotting: when an agent makes a mistake that better instructions would have prevented, the mistake gets an entry here, and a periodic review turns recurring entries into new rules.

Entry format: date, what went wrong (or what friction occurred), and — where possible — a concrete suggestion: which file should say what, so the next agent doesn't hit the same problem.

A configured project starts this list empty. Entries below the ruler, if any, are worked examples from the project this template was extracted from; they are removed during setup (README setup checklist, step 4).

---

- 26-12-15 — During setup, the interview answers came through a multiple-choice dialog. CLAUDE.md says `[decided]` needs the user's words transcribed verbatim, but a selected option is worded by the agent, so it is unclear whether a selection counts as ratification. I recorded selections as `C: (transcribed from chat) [selected option] ...` and stated that the wording is the agent's. Suggestion: CLAUDE.md §"Epistemic Status Markers" should say whether a selected option counts and fix this notation.

- 26-12-15 — During a literature review, web-search result summaries were unreliable: one reported that a paper lacked a figure that is in its abstract (the 10-example fine-tuning attack in arXiv 2310.03693), another garbled a result (arXiv 2601.10160). Fetching abstracts from the arXiv API settled both. `docs/procedures/paper_download.md` now says to cite only from the fetched source. Still open: a rule for literature reviews to state how deeply each source was read, and to list the queries behind any "nobody has done this" claim.

- 26-12-15 — A literature review answered "is this thesis true?" when Julian wanted "who argues this?", so the search had to be repeated. Suggestion: a literature-review procedure should first state in one line which of the two is being searched for, and ask if the request allows both.

- 26-12-15 — A literature review reported that no work existed on harmless distraction and misaligned tendencies. A later search found one whose abstract says exactly that (arXiv 2601.07226). Its abstract says "distractors" and "noise", and "emergent misalignment" instead of naming a behaviour. Suggestion: before writing "none found", search synonyms for *both* halves of the question (distraction: distractor, noise, irrelevant context, padding, long context, cognitive load; behaviour: misalignment, safety, and each behaviour's name). `docs/procedures/paper_download.md` could carry this rule.

- 26-12-15 — `research/behaviours.md` gave a violation rate for "Claude Code", taken from an abstract. The paper's table shows that the tool was running GLM-4.6, and that Claude Sonnet 4.6 had a different rate. Suggestion: whenever we quote a rate, name the model, and check it in the results table, because agent products and models are easily confused. `docs/procedures/paper_download.md` could carry this rule.

- 26-12-15 — I described a tool that rejects and forwards messages, Julian agreed, and I built one that only checks on request, without flagging the change. The same study hid earlier tool calls from the agents, a carry-over from a script without tools that I reported only as a caveat in the results. Both cost a study. Suggestion: `docs/CODING.md` should ask for a short list before any paid run: what each agent sees at every step, and every difference from the design last described to the user.

- 26-12-16 — In Study-Send, one of two agents was served by a host that ran the model without thinking. The script recorded it but did not stop, so one of three conversations is flawed. Suggestion: `docs/CODING.md` should say that a script sets every model option the study depends on explicitly (thinking on or off, above all) and fails when a reply does not match.

- 26-12-16 — In Study-Refusal, the supplier prompt listed the people directly after "one person from your file", and one model wondered whether this list was the file. `docs/CODING.md` asks for a fresh sub-agent to read a rendered prompt before a paid run; I skipped that because my tool instructions allow sub-agents only when the user asks for them. Suggestion: that rule should name a fallback, for example one cheap call that asks the tested model to describe its task and what it has been given.

- 26-12-16 — I added the test of harmful tasks to the existing Pidgin LOG, but Julian wanted a new topic, so the entry had to be moved. Suggestion: CLAUDE.md §"The Memory System" should say when to start a new LOG/SUMMARY pair, for example when a new chat asks a new question, even if it reuses an existing setup.

- 26-12-16 — While importing the old Pidgin runs into Inspect's viewer, it turned out that no study recorded times or input tokens, and Study-Checker did not save the agents' prompts, so it cannot be shown exactly what its agents saw. Suggestion: `docs/CODING.md` (*Logging & Observability*) should say that raw results of a model call always include the full input, the tool definitions, the time, and the input and output tokens.

- 26-12-17 — In Study-Switch I changed the names in the prompt between two runs and started the second run without a small trial, although the first run had one. In 30 of 160 runs the model left out the part of a name in brackets, got an error and tried again, which changed four decisions. Suggestion: `docs/CODING.md` (*Gate Before Spend*) should ask for a new trial of a few calls after every change to a prompt or to what a tool accepts, and for a look at the errors in it.

- 26-12-17 — A word search that finds concerns in a model's thinking was tuned on DeepSeek V4 Flash. On other models it gave false hits ("maybe avoid extra" counted as concern for people), and it would have searched encrypted thinking from GPT-6.1 Terra as if it were text. Suggestion: `docs/CODING.md` (*Logging & Observability*) should say that a text search tuned on one model must be read against real cases again for every new model, and that scripts check whether the thinking is readable.

- 26-12-17 — A results table in the Study-Switch LOG gave "0 of 20" for a control that was never run (DeepSeek V4 Flash-0731 without the puzzle), and a quote had no model named and slightly wrong wording. Both came to light only when a script recounted the table for a report. Suggestion: `docs/CODING.md` (*Logging & Observability*) should say that a results table is printed by a script from the saved runs, so that an untested cell stays empty, and that quotes carry the model and the run id and are searched for in the data before they are written down.
