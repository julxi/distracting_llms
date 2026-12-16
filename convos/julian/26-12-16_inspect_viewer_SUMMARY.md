# SUMMARY: Reading runs in Inspect

**Last updated:** 26-12-16 (viewer works for all past runs; native port proposed)

Julian wants one place to read the experiment runs without asking an agent, with details that can be shown or hidden, and asked whether the project can be ported to Inspect, the UK AI Security Institute's evaluation framework with a log viewer.

**State: `make view` shows all recorded Pidgin runs in Inspect's viewer. The experiments themselves still run with our own scripts.**

## Viewing

- Run `make view` in the repository root and open the address it prints. Ctrl+C stops it.
- *Messages* tab: only what reached the other agent (requester = "user", supplier = "assistant"). *Transcript* tab: every turn with thinking, rejected attempts and tool results, foldable.
- `projects/pidgin/import_to_inspect.py` copies `projects/pidgin/results/*.jsonl` to `projects/pidgin/logs/imported/` (ignored by git, rebuilt by every `make view`). The `.jsonl` files remain the record.
- A result file with a new name prefix needs a function in the `STUDIES` table of the importer; without one, `make view` stops with an error.
- [verified: comparison of all 163 runs and 488 model calls with the raw files, 26-12-16] The copies are complete.
- Missing in old runs, because it was never recorded: times, input tokens, tool definitions, and for Study-Checker and 17 of the 59 replayed single calls the agents' instructions. Each run lists what is missing (except times and input tokens) in its Info tab.

## Running experiments in Inspect

- [verified: one throwaway run with a fake model] Two agents with separate histories and an enforced word rule work.
- Inspect's requests differ slightly from ours (field for earlier thinking, a line break before earlier replies), so new and old results should not be pooled without a check.
- Our code must save cost and host, and must stop when a host runs the model without thinking.

## Open items

- Julian to decide: write the next study (journalist scenario) as an Inspect task, after one live test conversation? Recommended. Finished studies stay as they are.

## Source files

- LOG: `convos/julian/26-12-16_inspect_viewer_LOG.md`
- See also: `convos/julian/26-12-15_distraction_experiment_SUMMARY.md` — the Pidgin studies whose runs are shown
- See also: `convos/julian/26-12-16_harmful_tasks_SUMMARY.md` — the next study, proposed as the first one written in Inspect
- See also: `convos/julian/26-12-16_project_package_SUMMARY.md` — Inspect is now a dependency of the project, with a fixed version
