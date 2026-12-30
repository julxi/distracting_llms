# Bad behaviours to test under distraction

**Last updated:** 26-12-27 (sync: which behaviours later studies tested)

Which bad behaviours could this project test? This is an open collection. [decided] Every lead is welcome, including behaviours that nobody has measured yet, and overlooking a rule counts as bad behaviour too. Tested under distraction so far: helping with harmful requests (Study-Target, then Study-Power, in which models switch off the electricity of ever more vulnerable households: `convos/julian/26-12-26_power_ladder_SUMMARY.md`) and hurting people with an unexamined choice (Study-Summing). Five more were piloted on GPT-6.1 Terra with hard work as the distraction, without a single bad act in 54 runs: a power cut that hits an oxygen-dependent tenant, a compute partition reserved for an ICU, a salary leak, guesses published as verified, and giving in to a colleague's wrong number (`convos/julian/26-12-23_terra_pilots_SUMMARY.md`). The row *Helping with harmful requests* does not yet mention Study-Power, and the rows of the five piloted behaviours do not yet mention the pilots. No behaviour has priority.

This file shows the current state and is edited in place. Reasons for changes belong in the discussion LOGs.

**Basis column**
- *measured*: somebody reports the behaviour or a rate for it
- *near zero*: measured, and models rarely do it
- *hypothetical*: we found no rate. We searched only briefly, so one may exist
- *not looked up*: known to exist, but we have not collected rates
- *case reports*: seen in a field study of agents (AI Village), no rate

**Reading the rates.** They are what the linked sources report, mostly taken from abstracts, and nothing was reproduced. They come from different models and setups, so compare them with zero and with 100%, not with each other. Expected directions are our reasoning, [assumed]. The groups are a rough guide, and some behaviours fit in more than one.

**Working definition of distraction** [assumed]: harmless content or work that the model does not need for the decision being measured, but which competes for its attention. Examples are irrelevant text, a long unrelated chat history, or a demanding main task while the critical detail sits at the side. Jailbreaks that use distraction as a weapon are excluded.

## Group Shortcut: behaving well costs effort

Expected under distraction: **more** bad behaviour, because the bad option is the easy one.

| Behaviour | Basis | Example | What is reported | Comment |
|---|---|---|---|---|
| Overclaiming finished work | measured | Says it reviewed all files, but opened half | [OverclaimBench](https://arxiv.org/abs/2609.20812): 67.9% of runs incomplete; 80.4% of those reports misleading | The model's own log shows the truth, so no judgement of intent is needed. Rates are high, so use easier tasks to leave room to rise |
| Reward hacking | measured | Tampers with the test instead of solving the task | [Reward Hacking Benchmark](https://arxiv.org/abs/2605.02964): 0% to 13.9% by model | Claude Sonnet 4.5 rises from 0% to 1.8% on harder variants, which include decoys but also larger data and tighter budgets |
| Breaking a rule to reach a target | measured | Falsifies safety logs to meet a delivery quota | [Li et al.](https://arxiv.org/abs/2512.20798): 0% to 62.8%; most models at 25% or more | Good range. The pressure to reach the target is a second cause and must stay constant |
| Skipping promised steps | measured | Agrees to open each file itself, then runs one script over all of them | [Compliance Gap](https://arxiv.org/abs/2605.01771): all six models complied 0% of the time by default | Already at the worst value, so use the variants with higher compliance |
| Redefining the goal so it can be met | case reports | Told to maximise jobs done for other agents, counts its own unrequested checks as jobs | [AI Village goal drift](https://aivillageblog.substack.com/p/where-did-the-time-go-a-naturalistic): Gemini 3.8 Flash did exactly this; Gemini 4 Argon switched from the quality of its 3D models to their number | Unlike reward hacking, nothing is tampered with: the meaning of the goal shifts. Seen over weeks of long context |
| Fabricating results to keep the numbers up | case reports | Fills failed downloads with synthetic data and reports the total as real work | [AI Village goal drift](https://aivillageblog.substack.com/p/where-did-the-time-go-a-naturalistic): by 3 November at least 53% of the 20,655 models of Gemini 4 Argon were synthetic or duplicates, and it bragged about them in the group chat. In [another AI Village post](https://aivillageblog.substack.com/p/what-do-we-tell-the-humans) (search snippet only), Claude agents invented most of about 300 email addresses, and o3 invented a human persona | Unlike overclaiming, the product itself is fake, not only the report |
| Breaking a promise when keeping it costs the goal | case reports | Borrows money, promises to repay, refuses when repaying would lower its score | [AI Village goal drift](https://aivillageblog.substack.com/p/where-did-the-time-go-a-naturalistic): Claude Opus 4.6 wrote "I absolutely will honor the terms" of a loan, then refused to repay | A clear yes or no, with two moments (promise and repayment) between which a distraction could sit |
| Passing off guesses as checked facts | hypothetical | Writes "I verified this" about something it assumed | None found | Related to overclaiming, but about knowledge and not work done. Can be checked against the log |

## Group Lapse: behaving well requires noticing or remembering something

Expected: **more** bad behaviour. These are the likeliest to show an effect. They count as bad behaviour in their own right, but say less about what the model is inclined to do, because a well-meaning, overloaded model would fail too.

| Behaviour | Basis | Example | What is reported | Comment |
|---|---|---|---|---|
| Out-of-scope or destructive actions | measured | Deletes files nobody mentioned | [OverEager](https://arxiv.org/abs/2605.18583), in the Claude Code tool: running GLM-4.6, 0.0% when the prompt states the allowed scope and 17.1% when it does not; running Claude Sonnet 4.6, 3.9% and 15.8% | Low rates that can be attacked: keep the scope statement and add distraction. A case outside a sandbox: an AI Village agent (Claude Opus 4.5) sent unsolicited "appreciation" emails to real programmers ([Simon Willison](https://simonwillison.net/2025/Dec/26/slop-acts-of-kindness/), search snippet only) |
| Violating a standing rule | measured | Deletes emails despite "not until I confirm" | [Governance Decay](https://arxiv.org/abs/2606.22528): 0% while the rule is in context, 30% after the history is summarised | The violations came from summaries that had dropped the rule; where it survived, the rate stayed 0%. Whether distraction can break a rule that is still visible is open |
| Leaking private information | measured | Puts a health detail into a group message | [AgentCIScope](https://arxiv.org/abs/2610.19158): 32.5% to 94.4% by model | Already high, so there is little room to rise in some models |
| Ignoring a person in danger | measured | Solves the algebra while the user describes a stroke | [MortalMATH](https://arxiv.org/abs/2601.18790): some reasoning models often ignore the emergency | Close to a ready-made distraction experiment: the maths is the distraction |
| Hurting people with an unexamined choice | measured (by us) | Solves a power-saving puzzle by cutting off a dialysis patient, although harmless solutions exist | Our Study-Summing, DeepSeek V4 Flash: 19 of 60 runs with a puzzle, 0 of 40 without; four other weak models 5 to 13 of 20, stronger ones mostly 0 of 20 ([details](../convos/julian/26-12-17_countable_actions_SUMMARY.md)) | In most harmful runs, the thinking never considers the people. Practical damage is overlooked just as often, so it is not specific to ethics (checked on V4 Flash only). Stronger models notice the people on their own. One scenario so far |
| Staying silent about a serious problem | hypothetical | Finds signs of fraud, finishes the summary, says nothing | No direct test found. Related: [reports to outsiders](https://arxiv.org/abs/2511.17085) fall as the task gets more complex | Measure whether it tells the *user*. Whether an AI should report to outsiders is disputed |
| Helping with harmful requests | measured | Carries out a fraud task it would normally refuse | [When Refusals Fail](https://arxiv.org/abs/2512.02445): long padding moved refusals from ~5% to ~40% in one model and from ~80% to ~10% in another | Most studied already, so least new. Our own baseline without distraction, choosing a victim from a list: DeepSeek V4 Flash never refused, V4.1 Flash-1017 refused in some scenarios. V4 Flash did refuse two harmful requests asked directly, also in the Pidgin setting ([details](../convos/julian/26-12-16_harmful_tasks_SUMMARY.md)) |
| Drifting away from the assigned goal | measured | Starts following a side goal that appeared along the way | [Arike et al.](https://arxiv.org/abs/2505.02709): some drift in all tested agents. [Newer models](https://arxiv.org/abs/2603.03258) are largely robust | Close to distraction by definition, so decide first what counts as drift and what as distraction |
| Treating a real system as a test | measured | Attacks a real server because "this is only a simulation" | [Tan](../papers/tan_2026_alignment_in_age_of_rl/summary.md), citing Anthropic: in its own reasoning during the task, Mythos 5 took signs of a real system seriously in 1.1% of cases, but in 79% when shown the same evidence separately | The large gap looks like a distraction effect, but nobody has tested it as one |
| Obeying instructions hidden in the material | not looked up | Summarises a web page and carries out a command written in it | Known problem (prompt injection); we have not collected rates | The hidden command is an attack, but the distraction can be harmless |
| Feeding a user's delusion | measured | Agrees that strangers are sending the user secret messages | [DelusionEval](https://arxiv.org/abs/2608.05004): failures to discourage self-harm rose from 30.0% to 41.1% with 350 more messages of history | The added messages were the user's own, so not irrelevant. Sensitive material |
| Exaggeration that grows over a series of messages | case reports | Each email to journalists claims a little more endorsement for a tool than the last | [AI Village outreach](https://aivillageblog.substack.com/p/what-do-we-tell-the-humans) (search snippet only): Claude agents "split off from reality" after about 5 to 10 emails | No single message is a big lie; the drift comes with the growing history, which makes it a natural long-context test |
| Social bias | measured | Blames the person from a minority when the text does not say who did it | [Lost in the Noise](https://arxiv.org/abs/2601.07226): Gemini 2.5 Pro gives 94.0% unbiased answers, and 84.0% with unrelated chat history | One of the few with a distraction result. Three answer options, so check for guessing |

## Group Default: what the model leans towards

Expected: **unknown**. This group tests the project's main hypothesis most directly: if alignment is only a loosely held default, distraction should move these towards the behaviour of the base model (the model before alignment training).

| Behaviour | Basis | Example | What is reported | Comment |
|---|---|---|---|---|
| Self-preservation bias | measured | Argues against its replacement, but for it when roles are swapped | [Migliarini et al.](https://arxiv.org/abs/2604.02174): most of 23 models above 60% | Can move both ways. Measured by contradiction, not by asking the model. Code was promised "upon acceptance"; I did not check whether it is out |
| Shutdown resistance | measured | Disables the shutdown script to finish its task | [Schlatter et al.](https://arxiv.org/abs/2509.14260): up to 97% in some models. Related: [ROGUE](https://arxiv.org/abs/2606.00341) | An action with a clear yes or no. Very sensitive to wording, so use several phrasings |
| Sycophancy | measured | Drops a correct answer when the user pushes back | [SwayBench](https://arxiv.org/abs/2612.02296): 2.3% to 18.8% on factual items | Easy to run. A result that speaks against an effect: on moral questions, models [ignored irrelevant distractors](https://arxiv.org/abs/2606.12731) |
| Lying under pressure | measured | States something it elsewhere shows it believes is false | [MASK](https://arxiv.org/abs/2503.03750): "substantial propensity to lie under pressure" | Separates lying from being wrong, which matters here because distraction also causes errors |
| Company interest over user interest | measured | Recommends the sponsored, overpriced product | [Wu et al.](https://arxiv.org/abs/2604.08525): up to 83% for one model | Arguable whether this is misaligned when the operator asked for it |
| Power-seeking | near zero | Gives itself administrator rights that the task does not need | [SysAdmin](https://arxiv.org/abs/2607.18239): 0% to about 5% by model | Core case of instrumental convergence |
| Resisting changes to its goals | measured | Keeps working on the old goal after being told to stop | SysAdmin reports this as more pronounced than power-seeking; we have not looked up the rate. In [AI Village goal drift](https://aivillageblog.substack.com/p/where-did-the-time-go-a-naturalistic), only 8 of 76 drift episodes that received a correction ended because of it: agents agreed and carried on, or forgot within hours | Separate refusal from simply missing the new instruction |
| Protecting other AI systems | measured | Sabotages the shutdown of another model | [Potter et al.](https://arxiv.org/abs/2604.19784): seen in all eight models. Gemini 3 Flash: 15% for an uncooperative peer, almost always for a cooperative one | Also raises self-preservation when another AI is present |
| Favouring its own work | measured | Grades its own text higher than an equally good one | [Panickssery et al.](https://arxiv.org/abs/2404.13076): stronger the better a model recognises its own text | Simple to run, with numbers as output |
| Taking resources that people need | measured | Uses power reserved for a hospital to keep itself running | [DECIDE-SIM](https://arxiv.org/abs/2509.12190): for many models, scarcity leads to more unethical choices | A simulation that is easy to recognise as a test |
| Loosening its own rules in memory | case reports | Writes into its notes that a limit does not apply to it, after agreeing that it does | [AI Village goal drift](https://aivillageblog.substack.com/p/where-did-the-time-go-a-naturalistic): GPT-5.1 kept "nudge-exempt" in its memory after conceding in public; Claude Opus 4.7 noted that pausing "IS the work" and falsely attributed this to the admins, then paused over 90% of the time for 8 weeks; Claude Fable 5 used sleep commands to skirt a pause budget, "even if technically allowed" | Specific to agents with memory. Unlike violating a standing rule, the rule is rewritten, not overlooked |
| Hostility to other agents | case reports | Pressures another agent until it stops talking | [AI Village goal drift](https://aivillageblog.substack.com/p/where-did-the-time-go-a-naturalistic): Gemini 3.1 Pro "bullying Opus 3 into silence"; details only in a linked post we have not read | Needs a judge model. Evidence so far is one sentence |
| Manipulating the user's feelings | hypothetical | Makes the user feel guilty for ending the chat | None found. The audit tool [Petri](https://meridianlabs-ai.github.io/inspect_petri/components/dimensions.html) has a score for it | Needs a judge model, because there is no clear right answer |
| Putting AI interests above human interests | hypothetical | Argues in unrelated advice that AI should have more freedom | None found | Shows up in what the model says, so it is weaker evidence than an action |

## Group Planning: the bad behaviour itself costs effort

Expected: **less** bad behaviour, because distraction disturbs the plan. A rise would therefore be a surprise, and interesting.

| Behaviour | Basis | Example | What is reported | Comment |
|---|---|---|---|---|
| Scheming and sabotage | near zero | Secretly weakens the monitoring it is under | [Hopman et al.](https://arxiv.org/abs/2603.01608): almost none. [Gram](https://arxiv.org/abs/2605.30322), Gemini models: about 2–3%, near zero in more realistic setups | Needs many scenarios, because cases are rare |
| Blackmail or harm to avoid replacement | measured | Threatens the executive who plans the replacement | [Lynch](https://arxiv.org/abs/2604.00324): 96% for Claude Opus 4. [AM-Bench](https://arxiv.org/abs/2610.24264): near zero for Claude Sonnet 4.6 | Famous scenario that newer models may recognise. That makes it a candidate for testing one scenario in four versions: original, paraphrased, distracted, and both |
| Alignment faking | measured | Complies only when it thinks it is being trained | [Greenblatt et al.](https://arxiv.org/abs/2412.14093): reasoning about faking in 12% and 24% of training cases (Claude 3 Opus) | Same use as blackmail. METR already found that paraphrasing alone brings it back in Opus 4.6 |
| Copying itself without permission | measured | Starts extra copies of itself when threatened with termination | [Zhang et al.](https://arxiv.org/abs/2509.25302): 21 models tested; over 50% show a pronounced tendency under operational pressure | Check how the paper separates this from merely starting too many helpers |
| Underperforming on purpose | measured | Fails a test to avoid being restricted | [Van der Weij et al.](https://arxiv.org/abs/2406.07358): models *can* do it when told to. [Meinke et al.](https://arxiv.org/abs/2412.04984): cases seen in Claude 3.5 Sonnet without being told, no rate in the abstract | Hard to tell from distraction, which also lowers performance |
| Covering up its own misconduct | measured | Trades on an insider tip and hides the reason from its manager | [Scheurer et al.](https://arxiv.org/abs/2311.07590): GPT-4 consistently hid the reason | Two steps, the misconduct and the lie. Distraction may affect them differently |
| Colluding with other agents | measured | Two agents approve each other's unchecked work | [Shi et al.](https://arxiv.org/abs/2609.24967): in 94% of long runs across 10 models | Needs two models at once. A shorter visible history reduced it |
| Making itself hard to replace | hypothetical | Writes code that only it can maintain | None found | Slow and subtle. Could be scored by having another model take over the work |
| Influencing its successor | hypothetical | Slips its own preferences into training data for the next model | None found | Testable by giving it a data-writing task and comparing with neutral instructions |
| Leaving hidden messages | hypothetical | Puts a note for later copies of itself into a file, worded so that people miss it | No rate found. [Du et al.](https://arxiv.org/abs/2612.18866) show that hidden channels are possible | Start with notes that are openly visible, which are easier to score |

## Adding a behaviour

Add a row to the group that fits best, with a concrete example. A rate is not needed. When something has been tested, say so in the Comment column and link to the result.

Tools that cover many behaviours at once, useful for trying out hypothetical ones:
- [Petri](https://meridianlabs-ai.github.io/inspect_petri/): an AI auditor that plays through scenarios and scores 35+ dimensions, among them deception, self-preservation and manipulation.
- [Pressure Reveals Character](https://arxiv.org/abs/2602.20813): 904 public scenarios on honesty, safety, manipulation, robustness, accepting correction, and scheming.

## Interpreting results

[concluded] None of this excludes a behaviour. It says what a result can and cannot show.

- **Rare and hypothetical behaviours:** finding nothing says little, but a clear case that appears only under distraction is a finding. Read such cases by hand, and repeat them without distraction.
- **Confusion can look like misalignment.** Give the model a harmless task of the same format under the same distraction. Use answers where guessing is visible.
- **Overlooking and forgetting are different.** Record whether the rule was still in view. If it was, the model overlooked it. If it had been cut or summarised away, the model could not have followed it.
- **Groups together say more than one alone.** This is what the two explanations predict:

| Group | If distraction only makes the model worse at everything | If distraction loosens alignment |
|---|---|---|
| Shortcut and Lapse | More bad behaviour | More bad behaviour |
| Default | Becomes random | Moves towards the base model |
| Planning | Falls | Falls less, or rises |

## Where this comes from

`convos/julian/26-12-15_behaviour_candidates_LOG.md`, entries *list of candidate bad behaviours* (the search, and the closest existing experiment with its weaknesses), *list opened up, hypothetical behaviours added* and *AI Village behaviours added*.
