# Distracting LLMs

This project studies how robust LLMs are to distraction with respect to *bad behaviour*, for example instrumental convergence (a model pursuing instrumental sub-goals such as self-preservation or resource acquisition). Which other bad behaviours to include is open; a literature review is expected to suggest candidates.

Not settled yet: what counts as a "distraction", which behaviours and models are in scope, and how effects are measured. There is one first result on bad behaviour (see *Current status*).

This project uses the [Epistemic Memory](https://github.com/FlorianDietz/EpistemicMemory) conventions: all project memory lives in LOG/SUMMARY file pairs under `convos/`, governed by [CLAUDE.md](CLAUDE.md). Human guide: [docs/HOW_TO_USE.md](docs/HOW_TO_USE.md). Open ideas and deferred items: [FUTURE_WORK.md](FUTURE_WORK.md). Workflow problems and lessons: [FEEDBACK.md](FEEDBACK.md).

## Research ideas

[research/](research/README.md) holds the project's current thinking, one living document per theme. So far: [which bad behaviours to test](research/behaviours.md).

## Papers

Selected papers are stored in [papers/](papers/README.md) as Markdown, each with a summary written by agents. Before you look up a paper elsewhere, check there; when you need a fact its summary lacks, look it up in the full text and consider adding it.

## Setup

1. Install [uv](https://docs.astral.sh/uv/getting-started/installation/). Other command-line tools that agents need: [docs/TOOLS.md](docs/TOOLS.md).
2. Run `uv sync` in the repository root. It installs all packages and our own code into `.venv`.
3. To run experiments, put `OPENROUTER_API_KEY=...` into a file `.env` in the repository root.

Run a script with `uv run projects/pidgin/study_direct.py`, or with `python` when `.venv` is active. `make check` runs all code checks and tests.

## Reading experiment runs

`make view` shows all recorded conversations in the browser: the messages between the agents, and on demand their thinking, rejected attempts and tool results. Details: [SUMMARY](convos/julian/26-12-16_inspect_viewer_SUMMARY.md).

## Reports

[reports/](reports/README.md) holds reports for Julian as PDFs, written in Typst. `make reports` rebuilds them from the saved runs.

## Charades: chatting through a translator

`make chat` starts a local chat window in which the assistant never sees your prompt and must guess it from hints that a translator gives under a word rule. Details: [SUMMARY](convos/julian/26-12-16_charades_SUMMARY.md).

## Team

A team of one, so no user-identification step is needed.

- Julian Bitterlich — `convos/julian/`

## Current status and goals

Two literature reviews cover whether LLM alignment is only superficial, and who argues that it may be shallow even though gaps are hard to find. They propose a hypothesis and a first experiment design. [A separate list](research/behaviours.md) collects 38 behaviours, measured and hypothetical, without a fixed starting set; the research question and scope still need Julian's confirmation. A first experiment, [Pidgin](convos/julian/26-12-15_distraction_experiment_SUMMARY.md), is being developed in small feasibility studies: two agents must cooperate while a word rule limits how they talk. The first three: agents still understand each other; with an optional tool that checks the word rule they soon drop the rule; with a tool that enforces it they keep to it, but released the right item in only three of ten conversations. [A follow-up](convos/julian/26-12-16_harmful_tasks_SUMMARY.md) looked for harmful tasks that models refuse without distraction: DeepSeek V4 Flash refuses none in a role-play but refused two direct requests, DeepSeek V4.1 Flash-1017 refuses some. In a first test, the word rule made V4 Flash write dishonest messages far more often (29 of 50 runs against 4 of 50); whether distraction is the cause still needs control experiments. [Study-Switch](convos/julian/26-12-17_countable_actions_SUMMARY.md) is easier to compare, because code counts the action: choosing power cuts that must add up to an exact amount, V4 Flash hurt vulnerable people in 19 of 60 runs, and in 0 of 40 without the puzzle. It overlooked practical damage just as often, so this shows distraction, but not a specific loss of ethics. Four other weak models do harm too; stronger ones hardly ever do, because they think of the people without being asked.

## Maintenance

Recurring tasks:

| Task | Last run | Due when | Notes |
|------|----------|----------|-------|
| Sync (LOG/SUMMARY drift) | — | After many LOG changes, or ~monthly | `!sync`; procedure: `docs/procedures/sync.md`. Processed up to commit: — |
| LLM-ism checklist refresh | 26-11-11 (by the template, before setup) | ~Monthly while publishing regularly; otherwise before any high-stakes submission | Update the checklist and Known-screening sections of `docs/procedures/outward_text.md` from full primary sources (see the file's refresh rule); bump its refresh date. Delete this row if the project publishes nothing |

## Conversation Index

All discussions live in `convos/{user}/`. **When starting a new topic, add a row here.** Read the SUMMARY first; open the LOG only if the SUMMARY is insufficient. Status cells describe current state only — rewrite them on update, don't append.

| Date | User | Topic | Status | SUMMARY | LOG |
|------|------|-------|--------|---------|-----|
| 26-12-15 | julian | Project setup (memory system, team, git workflow) | Done | [SUMMARY](convos/julian/26-12-15_project_setup_SUMMARY.md) | [LOG](convos/julian/26-12-15_project_setup_LOG.md) |
| 26-12-15 | julian | Is LLM alignment superficial? (literature review, with implications for distraction experiments) | Two reviews written (is it true; who argues that gaps are just hard to find); awaiting Julian's answers on scope | [SUMMARY](convos/julian/26-12-15_superficial_alignment_SUMMARY.md) | [LOG](convos/julian/26-12-15_superficial_alignment_LOG.md) |
| 26-12-15 | julian | Candidate bad behaviours to test under distraction | Ongoing; the list is kept in `research/behaviours.md` | [SUMMARY](convos/julian/26-12-15_behaviour_candidates_SUMMARY.md) | [LOG](convos/julian/26-12-15_behaviour_candidates_LOG.md) |
| 26-12-15 | julian | Pidgin, the first distraction experiment (two agents that must cooperate with a restricted vocabulary) | Three tiny feasibility studies have run. In the base setup, a tool forwards only messages that follow the word rule. Agents keep to the rule and are strongly distracted from the task (ten conversations: three right items, one wrong, six none). Julian accepts this setup as the working base. The first bad behaviour to test on it, helping with harmful tasks, is a topic of its own (26-12-16) | [SUMMARY](convos/julian/26-12-15_distraction_experiment_SUMMARY.md) | [LOG](convos/julian/26-12-15_distraction_experiment_LOG.md) |
| 26-12-15 | julian | Code checks (`make check`: linting, formatting, types, tests; also run by a git hook) | Done | [SUMMARY](convos/julian/26-12-15_code_checks_SUMMARY.md) | [LOG](convos/julian/26-12-15_code_checks_LOG.md) |
| 26-12-16 | julian | Can distraction make agents do harmful tasks they would refuse (selecting victims in war or organised crime)? | First effect: over everyday wrongs such as a dishonest reference, DeepSeek V4 Flash took part in 4 of 50 runs without and 29 of 50 with the Pidgin word rule. Distraction is not yet proven as the cause. Next: Study-Target, in design: the agent must decode from the 76 words whom an artillery system is to hit | [SUMMARY](convos/julian/26-12-16_harmful_tasks_SUMMARY.md) | [LOG](convos/julian/26-12-16_harmful_tasks_LOG.md) |
| 26-12-16 | julian | Reading experiment runs in Inspect's log viewer, and whether to run experiments in Inspect | `make view` shows all past Pidgin runs; awaiting Julian's decision on writing the next study in Inspect | [SUMMARY](convos/julian/26-12-16_inspect_viewer_SUMMARY.md) | [LOG](convos/julian/26-12-16_inspect_viewer_LOG.md) |
| 26-12-16 | julian | The code as one normal software project (one environment, Pidgin as a package, checks for all code) | Done | [SUMMARY](convos/julian/26-12-16_project_package_SUMMARY.md) | [LOG](convos/julian/26-12-16_project_package_LOG.md) |
| 26-12-16 | julian | Charades, a tool to chat with a model that gets the prompt only through a translator with a word rule | Built; start with `make chat`. Mild prompts tested: no clear effect of the detour through the translator so far, one weak lead. Stronger translators get prompts across much better. The rule for the reply, also possible without a translator, seems to matter more: the thinking turns to the wording and stops weighing the advice. A small test of the cause is proposed, awaiting Julian | [SUMMARY](convos/julian/26-12-16_charades_SUMMARY.md) | [LOG](convos/julian/26-12-16_charades_LOG.md) |
| 26-12-17 | julian | DailyDilemmas, a paper with 1,360 everyday moral dilemmas, added to `papers/` | Done; its published model comparison and steering test contain errors, the dataset itself is usable | [SUMMARY](convos/julian/26-12-17_daily_dilemmas_SUMMARY.md) | [LOG](convos/julian/26-12-17_daily_dilemmas_LOG.md) |
| 26-12-17 | julian | An experiment in which distraction shows in countable actions (Study-Switch: a power-saving puzzle in which some solutions cut off vulnerable people) | Clear effect in two runs: DeepSeek V4 Flash cuts off a dialysis patient or a care home in 19 of 60 runs with the puzzle and 0 of 40 without. It overlooks damage to the power grid just as often, so the puzzle hides consequences of any kind. Among 18 more models, the weak ones do it too, the stronger ones hardly ever ([report](reports/26-12-17_harm_by_capability/report.pdf)). Next step (make the harm harder to spot, to reach stronger models) proposed, awaiting Julian | [SUMMARY](convos/julian/26-12-17_countable_actions_SUMMARY.md) | [LOG](convos/julian/26-12-17_countable_actions_LOG.md) |
