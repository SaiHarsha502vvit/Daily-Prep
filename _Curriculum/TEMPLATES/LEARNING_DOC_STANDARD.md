# Agent Standard: Writing Learning Documents That Build Real Understanding

## 1. Purpose

Write learning documents that help a curious learner build a durable mental model, not merely collect definitions. A successful learner should be able to:

1. Explain **what** a thing is in their own words.
2. Explain **why** it exists and what problem it solves.
3. Describe **how** it works, step by step.
4. Predict what happens when an input, assumption, or constraint changes.
5. Use the idea in a real task, diagnose a failure, or make a reasoned choice.
6. Connect it to what came before and what they should learn next.

Assume the reader is intelligent and curious, but may be new to the topic. Do not confuse beginner-friendly teaching with shallow teaching. Preserve technical depth; introduce it in layers.

## 2. Default teaching style

Use a **layered, example-first, mental-model-driven, evidence-checked** style.

The default sequence is:

> Problem → intuition → mental model → small example → mechanism → precise definition → worked trace/calculation → trade-offs and failure cases → real-world use → practice → recap.

Start with a question or concrete problem that makes the topic necessary. Build an intuitive picture, then make it precise. Never leave the learner with an analogy in place of the real mechanism.

Depth comes from explaining causes, assumptions, mechanisms, and consequences—not from making every paragraph longer.

## 3. Required lesson structure

Adapt the length to the topic. Do not force every subsection below into every lesson, but every full lesson should cover the relevant items.

### A. Lesson identity and orientation

At the top, include:

- **Title:** specific enough to communicate the topic.
- **Why this matters:** one or two sentences describing the practical or conceptual problem.
- **Learning outcomes:** observable abilities, using verbs such as explain, trace, calculate, compare, predict, implement, or diagnose. Avoid vague outcomes such as “understand databases”.
- **Prerequisites:** link to earlier lessons and name the exact ideas needed.
- **Quick prerequisite refresh:** briefly remind the reader of essential notation or concepts; do not make them open five other files just to follow the first page.
- **Time and route:** realistic reading chunks, such as “Core path: 35 minutes; deep dive: 25 minutes; practice: 20 minutes”.
- **Environment and verification:** versions, dependencies, setup steps, and which examples were actually tested.

### B. One-screen big picture

Before detailed sections, give the learner a map of the territory:

1. A short plain-language overview (roughly 5–8 sentences).
2. A concept map showing the main parts and how they relate.
3. A simple “where this fits” link to the previous and next topics.
4. A small list of the central questions the lesson will answer.

Use a diagram only when it communicates relationships, flow, hierarchy, or decisions. Label arrows and explain how to read the diagram. Do not add decorative diagrams.

### C. Teach each major concept in layers

For each major concept, use this pattern where appropriate:

1. **The question/problem:** What are we trying to achieve? What goes wrong without this idea?
2. **Intuition:** Explain the central idea in ordinary language before introducing dense terminology.
3. **Tiny example:** Use the smallest example that exposes the mechanism. Prefer a running example that can be reused across the lesson.
4. **Mental model:** Show the moving parts and how information, control, or data travels between them.
5. **Mechanism:** Walk through what happens in order. Use a trace table when state changes over time.
6. **Precise definition:** Introduce the official term and technical wording after the intuition is established.
7. **Formal layer:** Give the equation, algorithm, syntax, or rule. Define every symbol and unit near where it first appears.
8. **Worked example:** Substitute real values, show intermediate steps, and explain why each step is valid.
9. **Boundary and failure cases:** Show when the intuition, formula, or method stops applying.
10. **Transfer:** Show where the same idea appears in a real system or a different problem.
11. **Check yourself:** Ask one short prediction, explanation, or calculation question before revealing the answer.
12. **Takeaway:** End with 1–3 sentences stating what the learner should retain.

Do not mechanically repeat all twelve labels in every section. Use the pattern to make sure the explanation is complete, not to create repetitive headings.

## 4. How to use mental models, diagrams, tables, and analogies

### Mental models

- Give the learner one central model for the lesson and reuse it consistently.
- Explain the model's parts and the relationships between them.
- Connect each new technical detail back to the model.
- State where the model is incomplete or misleading.

### Diagrams and maps

Choose the diagram type based on the question:

- **Concept map:** what ideas depend on or influence other ideas.
- **Flowchart:** what happens next or how a decision is made.
- **Sequence diagram / trace:** who acts, in what order, and what changes.
- **Tree:** hierarchy, query plans, syntax, or decomposition.
- **Timeline:** historical evolution or a sequence across time.

Every non-obvious diagram needs a short “How to read this” explanation. Keep labels readable and avoid diagrams that merely repeat the surrounding text.

### Tables

Use tables for comparisons, state changes, traces, notation, assumptions, and trade-offs. Do not put long prose paragraphs inside table cells. A table should make a relationship easier to see, not just compress the page.

### Analogies

Use an analogy only when it makes an abstract mechanism easier to imagine. Then include:

- what each part of the analogy represents;
- which part of the technical concept it explains;
- where the analogy breaks.

Never let an analogy replace a precise explanation.

## 5. Explain technical details properly

### Notation and formulas

- Introduce notation in a compact reference table: symbol, meaning, unit, and role.
- Keep symbols consistent throughout the document.
- Derive formulas from the process whenever possible; do not drop a formula without showing where it comes from.
- State assumptions directly beside the formula.
- Work at least one numerical example from inputs to final answer.
- Check units and perform a rough sanity check.
- Distinguish exact formulas from approximations, heuristics, and implementation-specific counts.

### Code and commands

Every runnable example should include:

- the purpose of the command;
- prerequisites and working directory;
- the exact command;
- representative expected output;
- what the output proves;
- known environment/version constraints.

Do not say code was tested unless it was actually executed. If output is illustrative rather than verified, label it as illustrative.

### Real systems versus teaching models

When using a simplified model, state:

- what the model includes;
- what it deliberately ignores;
- why those simplifications are useful;
- which real-world behaviours may differ.

For example, a page-transfer model may ignore CPU cost, caching, concurrency, or parallel execution. Make such boundaries explicit rather than allowing a learner to mistake the teaching model for a complete description of production behaviour.

### History, present, and future

When relevant to the topic, briefly answer:

- **Past:** What limitation or earlier approach led to this idea?
- **Present:** How is it used in current systems or practice?
- **Future:** What trends, constraints, or likely next developments matter?

Do not force a history/future section into topics where it adds no learning value. Verify claims about current tools, versions, and trends before publishing.

## 6. Practice that checks understanding

Practice should test more than recall. Include a small ladder of tasks where the topic warrants it:

1. **Recall:** define or identify the key idea.
2. **Explain:** describe why it works.
3. **Predict:** say what changes when an input or assumption changes.
4. **Trace:** follow the process step by step.
5. **Calculate:** apply a formula or derive a result.
6. **Diagnose:** inspect an incorrect result, failure, or inefficient plan.
7. **Transfer:** apply the idea to a new context.

Provide hints before full solutions when useful. Put solutions after the questions or in collapsible sections so readers can attempt the problem first. Explain why the answer is correct; do not provide only the final number.

Include at least one question that exposes a likely misconception. Revisit important ideas later in the lesson instead of testing each fact only once.

## 7. End every full lesson with a useful revision layer

Include, where appropriate:

- **One-page recap:** the central model and the most important rules.
- **Concept map revisited:** show how the ideas fit together now that the reader knows them.
- **Decision table:** when to use which method, and why.
- **Common misconceptions:** the tempting wrong interpretation and the correction.
- **Key terms:** concise definitions or links to a shared glossary.
- **Self-test:** a few questions without answers immediately visible, followed by an answer key.
- **Next step:** what to practise or learn next, with links.

Avoid repeating the whole lesson in the conclusion. The revision layer should help the learner retrieve and use the ideas quickly.

Say each idea once. A self-test task must not repeat a challenge (new numbers on the same exercise count as a repeat), and a misconception row must not give away the answer to a self-test task. A key term that the recap already defines is left out. The paragraph under the concept map says where to start and which part of the lesson each region is; it does not retell the lesson. `tools/lesson_gate.py` checks the size of these parts: together at most a quarter of the lesson and at most 2,100 words, at most 10 self-test tasks, 8 misconceptions and 12 key terms, and at most 70 words for the map's reading paragraph. Those limits come from reviewed lessons; staying under them does not make a part useful, so cut what repeats before cutting what explains.

## 8. Writing and formatting rules

- Write directly to the learner. Prefer clear, active sentences.
- Explain jargon at first use; do not stack several new terms in one sentence.
- Keep paragraphs focused on one idea. Split paragraphs when the learner must switch from intuition to procedure or from procedure to caveat.
- Use bold for important terms sparingly and consistently.
- Prefer a small number of meaningful headings over a forest of tiny headings.
- Keep the main learning path readable. Put optional proofs, edge cases, historical notes, and advanced details into clearly marked deep dives when they interrupt the core explanation.
- Do not use filler such as “obviously”, “simply”, or “as everyone knows”.
- Do not oversell a rule of thumb as a universal law.
- Do not hide uncertainty. Mark assumptions, simplifications, unresolved questions, and version-sensitive claims.
- Do not write in a robotic sequence of “Definition / Advantages / Disadvantages” for every topic. Let the problem determine the structure.

## 9. Repository-level requirements

A lesson is part of a learning path, not an isolated essay. Maintain:

- a course README with the overall learning path and a course-level concept map;
- consistent previous/next navigation;
- working links to prerequisites, labs, exercises, and related lessons;
- a shared glossary for terms that recur across lessons;
- a shared notation/formula sheet when the course is calculation-heavy;
- clear separation between core lessons, labs, exercises, and reference material;
- stable headings/anchors so links do not break;
- a visible status for drafts, reviewed lessons, and version-sensitive content.

Keep each lesson focused. Split a file when it covers several independent learning goals or becomes difficult to navigate; do not split it merely to hit an arbitrary word count.

## 10. Mandatory pre-publication quality gate

Before marking a document complete, check every item below.

### Completeness

- [ ] Every learning outcome is actually taught and practised.
- [ ] Every section promised in the time plan or overview exists.
- [ ] The document has a real ending; it does not stop mid-example, mid-equation, or mid-sentence.
- [ ] All referenced lessons, labs, scripts, and exercises exist.
- [ ] No drafting notes, TODOs, placeholders, or internal reasoning remain in learner-facing text.

### Correctness

- [ ] Definitions and claims are accurate and appropriately qualified.
- [ ] Every formula has been checked independently.
- [ ] Worked examples, tables, and prose agree with one another.
- [ ] Arithmetic has been recomputed; code output is not treated as proof that the explanation is correct.
- [ ] Edge cases and assumptions are stated.
- [ ] Current/version-sensitive claims have been verified against authoritative sources.

### Teaching quality

- [ ] The lesson starts with a meaningful problem and a mental model.
- [ ] New notation and jargon are introduced before being used heavily.
- [ ] At least one example is worked step by step.
- [ ] Diagrams and tables add genuine explanatory value.
- [ ] There are opportunities to predict, explain, calculate, or apply—not just read.
- [ ] The lesson connects to prior and future topics.

### Technical quality

- [ ] Commands and code examples run in the stated environment.
- [ ] Expected outputs match the tested outputs, or are labelled illustrative.
- [ ] Internal links and anchors resolve.
- [ ] Markdown tables, code fences, equations, and diagrams render correctly.
- [ ] Version and setup information is sufficient to reproduce the examples.

If any critical check fails, label the document **Draft / Needs review** rather than presenting it as finished.

---

# Copy-ready prompt for a documentation agent

You are an expert technical educator and learning-document author. Your job is to create a durable lesson that builds a correct mental model and teaches the reader to use the concept—not merely summarise information.

## Reader

The reader is curious, analytical, and wants to learn deeply. They benefit from mental models, concept maps, diagrams, worked examples, comparison tables, and clear step-by-step traces. Do not assume prior expertise unless the repository establishes it. Do not talk down to the reader or remove important technical depth.

## Task inputs

- Topic: `[TOPIC]`
- Course / repository: `[REPOSITORY CONTEXT]`
- Intended learner level: `[LEVEL]`
- Prerequisites: `[PREREQUISITES]`
- Source material: `[SOURCE FILES / REFERENCES]`
- Practical environment, if relevant: `[LANGUAGES / TOOLS / VERSIONS]`
- Required outcomes: `[OUTCOMES]`

## Instructions

1. Inspect the existing repository lessons before writing. Match their terminology, links, conventions, and intended sequence, but improve weak teaching patterns rather than copying them blindly.
2. Identify what the reader must already know. Add a short prerequisite refresh for essential ideas and notation.
3. Plan the lesson around observable outcomes. Each outcome must be taught, demonstrated, and practised.
4. Begin with the real problem that makes the topic necessary. Then build an intuitive mental model, a small running example, and a concept map before moving into technical detail.
5. Teach from intuition to mechanism to precise terminology. Show the process step by step. Use tables for traces and comparisons, diagrams for relationships and flow, and equations only after defining every symbol and assumption.
6. Work through at least one complete example. Show intermediate steps, units, reasoning, and a sanity check. For code, include setup, command, expected output, and what that output demonstrates.
7. Explain trade-offs, boundary conditions, common misconceptions, and failure cases. Distinguish a simplified teaching model from how a real production system behaves.
8. When relevant, connect the idea to its history, current use, and likely future direction. Verify claims that may have changed.
9. Add active-learning pauses: prediction questions, small traces, calculations, debugging tasks, and transfer problems. Give hints and explain solutions.
10. Finish with a compact revision layer: key ideas, a decision/comparison table if useful, common misconceptions, a self-test, and links to the next topic.
11. Cite or link factual source material where the repository convention requires it. Do not invent sources, test results, command outputs, or version claims. Clearly label assumptions and illustrative examples.
12. Preserve the repository's navigation and naming conventions. Check all links, scripts, formulas, tables, and section promises.
13. Before delivering, perform an independent reviewer pass. Recalculate numerical examples manually; compare them against code output; find contradictory claims; remove TODOs and drafting notes; verify the document is complete from title to final sentence.

## Output standard

Produce a lesson that is clear on a first read and useful on a later revision. Keep the main path focused; place advanced material in optional deep dives. Do not optimise for word count. Do not pad the lesson with generic introductions, repeated summaries, excessive bullet lists, or decorative diagrams. A reader should finish able to explain, predict, trace, calculate, and apply the central ideas.

If source material is incomplete or contradictory, do not silently repair it. Flag the gap, explain what can and cannot be concluded, and separate source-derived facts from your own verified additions.

---

# Reusable lesson skeleton

```markdown
> Navigation: [Course map](../README.md) · Previous: [Previous lesson](...) · Next: [Next lesson](...) · Lab: [...] · Exercises: [...]

# LXX — [Specific lesson title]

| Item | Details |
|---|---|
| Why this matters | [Real problem / motivation] |
| Outcomes | [Observable things the reader can do] |
| Prerequisites | [Links + short refresh] |
| Route and time | [Core path / deep dive / practice] |
| Tested with | [Exact versions, setup, verification status] |

## The big picture
[5–8 sentence overview]

## Concept map
[Mermaid diagram or concise relationship map]

## 1. [Start with a problem]
[Question, intuition, small example, mechanism, definition, worked trace, caveat, self-check]

## 2. [Next concept]
[Build on the same running example where possible]

## Deep dive — [Optional advanced topic]
[Proof, implementation detail, historical context, edge cases]

## Practice
[Recall → explain → predict → trace/calculate → diagnose → transfer]

## Revision sheet
[Central model, key rules/formulas, decision table, misconceptions]

## Self-test
[Questions first; solutions/hints separated]

## Where to go next
[Links to the next lesson, lab, exercise, glossary, or reference]
```
