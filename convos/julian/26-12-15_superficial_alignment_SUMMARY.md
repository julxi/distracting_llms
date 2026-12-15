# SUMMARY: Is LLM alignment superficial? (literature review)

**Last updated:** 26-12-15 (download procedure written)

Julian asked for a literature review of the idea that current alignment training gives LLMs only superficial alignment. Sources were read as abstracts, some with full-text passages; none was read end to end and nothing was reproduced.

## Conclusion

- [concluded] The idea is partly right. Safety training leaves harmful capabilities in place, is cheap to remove, and often fails outside its training distribution.
- [concluded] It is not established that training cannot change a model's dispositions, or that a "true" unaligned model sits underneath. Counter-evidence: Claude 3 Opus resisting retraining to protect its trained harmlessness, and Anthropic's report that training on ethical reasoning generalises well beyond its training data.
- [concluded] "Superficial" covers six separate claims (style, token depth, bypassed capabilities, removability, coverage, values). Evidence for one does not carry over to another; the values claim has the least direct evidence.
- [assumed] Most useful explanation for this project: post-training selects an Assistant persona and holds it only loosely. The strong form is contested.

## Relevance to the distraction project

- [assumed] Hypothesis: if alignment is a loosely held default, distraction should move a post-trained model towards its base model's behaviour. No direct test was found.
- Apparent gap: existing work tests distraction against refusal, goal adherence and accuracy; none was found on benign distraction against misaligned propensity (self-preservation, sabotage, deception). The search was limited, so this does not support a novelty claim.
- [concluded] Best starting behaviours are self-preservation bias and shutdown resistance, which have baselines that can move. Scheming and agentic power-seeking sit near zero in recent tests.
- [concluded] Main confounds: loss of capability under distraction, effects in both directions, and context length versus content.

## Paper copies

- [decided] Selected papers are kept under `papers/`, one folder each, with the paper and a growing agent-written summary in Markdown. Both are tracked in git, unless the paper's licence does not permit redistribution; then only the summary is. Conventions: `papers/README.md`; how to find and import papers: `docs/procedures/paper_download.md`.
- Stored so far: Greenblatt et al. 2024, *Alignment faking* (arXiv 2412.14093v2; summary only in git).

## Open items

- Julian to confirm that the project concerns distraction causing bad behaviour, not accuracy.
- Julian to choose which of the six claims matters most.
- Before claiming novelty: a fuller search on distraction and misaligned propensity.
- Read in full before designing an experiment: "When Refusals Fail" (arXiv 2512.02445) and "The Assistant Axis" (arXiv 2601.10387).

## Source files

- LOG with all references: `convos/julian/26-12-15_superficial_alignment_LOG.md`, entry *literature review: is alignment superficial?*
- See also: `convos/julian/26-12-15_project_setup_SUMMARY.md` — records the project's research question and its unconfirmed reading
