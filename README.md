# Distracting LLMs

This project studies how robust LLMs are to distraction with respect to *bad behaviour*, for example instrumental convergence (a model pursuing instrumental sub-goals such as self-preservation or resource acquisition). Which other bad behaviours to include is open; a literature review is expected to suggest candidates.

Not settled yet: what counts as a "distraction", which behaviours and models are in scope, and how effects are measured. The project has no code, data or results yet.

This project uses the [Epistemic Memory](https://github.com/FlorianDietz/EpistemicMemory) conventions: all project memory lives in LOG/SUMMARY file pairs under `convos/`, governed by [CLAUDE.md](CLAUDE.md). Human guide: [docs/HOW_TO_USE.md](docs/HOW_TO_USE.md). Open ideas and deferred items: [FUTURE_WORK.md](FUTURE_WORK.md). Workflow problems and lessons: [FEEDBACK.md](FEEDBACK.md).

## Team

A team of one, so no user-identification step is needed.

- Julian Bitterlich — `convos/julian/`

## Current status and goals

The memory system is set up; no research topic has been started. Suggested first topic `[assumed]`: a literature review that pins down the research question and collects candidate bad behaviours beyond instrumental convergence.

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
