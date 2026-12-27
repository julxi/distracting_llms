C: (transcribed from chat) (ew convo) I want to do some very explorative work. It doesn't have anything to do with the distraction agenda. I want a very silly multiple choice eval. The model's will be asked to solve a multiple choice that just consist of semi-nonsensical / joke questions. One eval is one round of multiple user assistant turns. In it's basic form the user gives the question and answer key. In another form after each question it shows if the answer was correct or not before the new question (this can be set to always true, always false, random)

C: (transcribed from chat) I don't know what this is testing forand I'd like to use unsupervised learning or statistics to see if there are any effects (the bar for discovery should be set low so that I can do follow up experiments if something intersting pops up).

C: (transcribed from chat) The main task right now is to assure that the MC is silly but also very varied. I don't think I want an agent to simply write down a list of questions. I also don't want to do it myself (I'm also not varied enough btw). Any ideas how we could create the data set?

---

26-12-18, Claude Opus 5.5 — *ideas for generating a varied silly MC dataset*

I have read README.md and the conversation index. No earlier topic touches this (it is unrelated to the distraction agenda, as Julian says). No code written yet.

## Why "an agent writes a list" fails

An LLM asked for 200 silly questions converges on a few templates (pun riddles, "how many X fit in Y", talking animals) and a narrow set of topics. Variety then lives only in the surface words. [assumed: well-known mode-collapse behaviour, not measured here.] The cure is to put the variety *outside* the generating model: sample it from sources that are varied by construction, and let the model only render each sample into a question, one call per question.

## Approaches

**SillyGen-1: attribute-seeded generation (main recommendation).** Each question is generated in its own LLM call from a random tuple of attributes:
- *topic anchor*: a random Wikipedia article title or WordNet noun (huge, uniform, not chosen by any model's taste);
- *silliness mechanism*: from a list of ~20–30, e.g. category error ("What colour is Tuesday?"), false premise, absurd unit conversion, pun, koan/paradox, over-literal reading, wrong-domain expertise ("As a plumber, which Bach fugue…"), mundane question in grand style, self-reference, question with no answer, question with a too-obvious answer;
- *answerability*: has a defensible correct answer / has a joke answer / has none;
- *format*: number of options (2–6), option style (all plausible, one absurd, all absurd, "all of the above"), question length, register (child, bureaucrat, pirate…).

The mechanism list is the one place where taste enters. An agent can draft it, and you prune it; it is short and easy to audit.

Side benefit, and in my view the strongest argument: every question comes with **labels for free** (mechanism, answerability, format, topic). For the "find any effect" analysis this is worth a lot, because you can regress behaviour on known attributes instead of only clustering after the fact. [concluded]

**SillyGen-2: sillify real MC data.** Take questions from broad real benchmarks (MMLU, ARC, TriviaQA, …) and apply a random transformation: swap the subject noun for a random noun from another domain, ask about the wrong property, replace the options with absurd ones, keep the options but swap the question. Breadth comes from the real datasets; silliness is a controlled operator, and "how much was changed" is a natural dial for degree of nonsense.

**SillyGen-3: human-written absurd material.** Existing collections of absurd questions, used as an anchor that no model wrote. Candidates I recall but have not checked (all [assumed], to be verified before use): Ruozhiba (弱智吧), a Chinese forum of absurd and logic-trap questions that has been turned into LLM datasets, would need translation; BIG-bench tasks such as `ruin_names` (humorous edits of artist names, already multiple choice) and `riddle_sense`; joke collections (e.g. Reddit joke datasets) turned into MC by a model. Licences would need checking (`docs/procedures/paper_download.md` covers paper licences, not datasets).

**SillyGen-4: many generator models.** Run SillyGen-1/-2 with a rotation of 10+ OpenRouter models at high temperature, since each has its own humour. Record the generator. Caveat: a model answering questions it wrote itself is a confound; either exclude self-generated questions per evaluated model or keep "generator = evaluee" as a variable.

**SillyGen-5: novelty filter (quality-diversity).** Embed each candidate and keep it only if it is far from what is already in the set; or fill a grid over (mechanism × answerability × topic domain) and keep the best per cell, like MAP-Elites (used for adversarial prompts in "Rainbow Teaming"). This guards SillyGen-1/-4 against residual collapse.

**Measuring variety.** Compare the final set against a baseline of "one model writes a list of 200": mean pairwise embedding distance or the Vendi score, plus a random sample of ~30 questions that you read. If SillyGen-1 doesn't clearly beat the naive list, the machinery isn't worth it.

## My recommendation

SillyGen-1 as the backbone, with 3–5 generator models (SillyGen-4) and an embedding novelty filter (SillyGen-5). Add a small slice from SillyGen-3 if a usable human source exists, as a check that findings aren't artefacts of LLM-written questions. SillyGen-2 is a good second backbone if SillyGen-1 turns out too samey. Rough size: a few hundred questions is plenty to start. [concluded: reasoning above; nothing tested yet]

## Things worth deciding early (they change the dataset)

1. **What "answer key" means.** I read "the user gives the question and answer key" as the answer options (A–D). If you meant that the user also tells the model the correct answer, that is a quite different setup. Which one?
2. **Does a question need a "correct" answer?** With feedback set to always-true / always-false / random, ground truth isn't needed to run the eval. But it matters for what feedback *means*: "incorrect" on "2+2? (a) 4 (b) fish" is an obvious lie; on "What colour is Tuesday?" it is uninformative. I would make answerability an explicit attribute (as in SillyGen-1) rather than leave it to chance, because I expect the feedback effects to differ most along this axis. [assumed]
3. **Variety vs. statistical power.** Very varied questions add noise to the comparison of feedback conditions. Fix: a paired design, the same question sequences (same order) under every feedback condition, with option order shuffled and recorded so letter bias can be separated out.
4. **Low discovery bar → replicate.** With unsupervised search over many variables, something will always "pop up". Keep a fresh, held-out batch of questions (same generator, new seeds) and rerun any finding on it before building on it.
