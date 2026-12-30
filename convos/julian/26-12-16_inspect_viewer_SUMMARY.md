# SUMMARY: Reading runs in Inspect

**Last updated:** 26-12-27 (sync: the open decision was overtaken by practice, since every study from Study-Direct on is written for Inspect; state rewritten)

Julian wants one place to read the experiment runs without asking an agent, with details that can be shown or hidden, and asked whether the project can be ported to Inspect, the UK AI Security Institute's evaluation framework with a log viewer.

**State: done. `make view` shows all recorded runs in Inspect's viewer: the early Pidgin scripts through an importer, and every study since Study-Direct (26-12-16) directly, because those are written for Inspect and save Inspect logs.**

## Viewing

- Run `make view` in the repository root and open the address it prints. Ctrl+C stops it. It reads `projects/pidgin/logs/`, where all studies write their logs, also Study-Campaign in `projects/campaign/`.
- *Messages* tab: only what reached the other agent (requester = "user", supplier = "assistant"). *Transcript* tab: every turn with thinking, rejected attempts and tool results, foldable.
- Old scripts (Study-Talk, Study-Checker, Study-Send and its probe, Study-Refusal): `projects/pidgin/import_to_inspect.py` copies `projects/pidgin/results/*.jsonl` to `projects/pidgin/logs/imported/` (ignored by git, rebuilt by every `make view`). The `.jsonl` files remain the record. A result file with a new name prefix needs a function in the `STUDIES` table of the importer; without one, `make view` stops with an error.
- [verified: comparison of all 163 runs and 488 model calls with the raw files, 26-12-16] The copies are complete.
- Missing in old runs, because it was never recorded: times, input tokens, tool definitions, and for Study-Checker and 17 of the 59 replayed single calls the agents' instructions. Each run lists what is missing (except times and input tokens) in its Info tab.
- Charades chats are not in `make view`, at Julian's request (a separate project; `convos/julian/26-12-16_charades_LOG.md`).

## Running experiments in Inspect

- The proposal here was to write the next study as an Inspect task and leave the finished scripts as they are. That is what happened, without a recorded decision by Julian: Study-Direct (`projects/pidgin/study_direct.py`, in the harmful-tasks topic) was the first study written for Inspect, and all later studies followed (Study-Ladder, Study-Summing, Study-Target, Study-Target2, Study-Power, the Terra pilots, Math-Only, Study-Campaign). The finished scripts were not rewritten.
- The proposed live check of an Inspect version of Study-Send against the old code was not run, because Study-Send was never ported; the throwaway Inspect version with a fake model [verified: one run] was not kept.
- Inspect's requests differ slightly from ours (field for earlier thinking, a line break before earlier replies) [verified: captured request to a local test server], so results of the old scripts and of Inspect studies should not be pooled without a check.
- Our code must save cost and host, which Inspect does not copy into its results, and must stop when a host runs the model without thinking.

## Open items

None.

## Source files

- LOG: `convos/julian/26-12-16_inspect_viewer_LOG.md`
- See also: `convos/julian/26-12-15_distraction_experiment_SUMMARY.md` — the Pidgin studies whose runs are shown
- See also: `convos/julian/26-12-16_harmful_tasks_SUMMARY.md` — Study-Direct and Study-Target, the first studies written for Inspect
- See also: `convos/julian/26-12-16_project_package_SUMMARY.md` — Inspect is now a dependency of the project, with a fixed version
- See also: `convos/julian/26-12-21_target_clock_SUMMARY.md` — how the viewer shows the reasoning summaries of OpenAI models (LOG entry *summaries in the viewer, summary length, and progress since Study-Target*)
