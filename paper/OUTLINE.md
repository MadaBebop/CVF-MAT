# Paper outline

Working draft, 29 December 2026. Structure and evidence only, no final prose. "Test N" refers to the numbered tests in [`experiments/RISULTATI.md`](../experiments/RISULTATI.md).

**Candidate venue:** [ALA 2027](https://ala2027.github.io/) (workshop at AAMAS), "original work" track: 8 pages plus references and appendices. Deadline 24 January 2027. The [call for papers](https://groups.google.com/g/rl-list/c/1eWoe5wilkE) explicitly welcomes negative results; LLM-based coordination and communication restrictions are among the workshop's topics.

## The paper in one sentence

A reaction-diffusion field can coordinate LLM agents on dependent tasks without a central controller, and it keeps working when half of its communications are lost, but simpler message passing does the same at lower cost.

## Working titles

1. **Do LLM Agents Need a Field to Coordinate? Reaction-Diffusion against Simple Message Passing** (preferred: states the question, promises no win)
2. Coordinating LLM Agents with a Reaction-Diffusion Field: An Honest Comparison
3. What a Continuous Field Adds to LLM Agent Coordination, and What It Does Not

## Research questions

| | Question | Answer | Evidence |
|---|---|---|---|
| RQ1 | Can a field enforce real task dependencies with no central controller? | Yes, close to an ideal graph | Tests 5, 6 |
| RQ2 | Does it adapt when a decision changes midway? | Yes: fewer calls than restarting the graph, more than an updated list | Tests 7, 8 |
| RQ3 | Is it better than direct messages between tasks? | No, at any realistic task duration | Test 8 |
| RQ4 | Does it have an advantage when communications are lost? | Only over messages with no remedy or a slow one; gossip on the same grid is better | Test 10 |
| RQ5 | Would a better-tuned wave change the answer? | No: none of 8 waves beats messages or gossip, and the fastest become unreliable | Test 11 |

## Contributions to claim

1. A working coordination mechanism: task-completion news travels as a reaction-diffusion wave, and a threshold turns the field into discrete LLM agent activations.
2. A multi-level news scale ("done", "being redone", "redone") that carries revisions through the same wave.
3. A paired comparison of the field with a central list, direct messages, repeated messages, relayed messages and gossip, on the same projects and the same saved model answers.
4. An explanation of the result: the robustness comes from redundant local repetition, not from the equation.
5. Code, raw data and saved model answers, so every table can be rebuilt without a GPU.

## Abstract: points to cover

- Field-based coordination of LLM agents is being proposed again. The closest system beats rivals that handle one part of the problem at a time, so it is unclear what the field itself adds.
- What we built, in one line.
- Setup: 100 projects of 9 dependent tasks, one local LLM (`qwen3.5:9b`), paired comparisons.
- Good news: all projects completed, +0.18 ± 0.09 calls over an ideal graph.
- Bad news: direct messages need fewer calls and less time at every realistic duration.
- With 50% loss the field still completes every feasible project, but so do repeated messages and gossip, at lower cost.
- Tuning the wave does not change this.
- Takeaway: compare any field against messages with acknowledgements and against gossip.

## Sections

### 1. Introduction (1 page)

- Today's multi-agent LLM systems route work through hand-written graphs or a central orchestrator.
- The appeal of a shared medium: no controller, local decisions, tolerance to faults.
- The gap, checked on version 4 of Rodriguez 2026 (17 December 2026):
  - Their field solves 43.7% of the scheduling problems, against 9.3% for a central controller and for a conversation. Those two handle one region at a time, the field several. No rival is parallel without a field.
  - Their ablation finds no measurable effect of propagation (36.7% without, 40.0% with everything on, 36.7% with everything off, 30 trials each). They credit parallel dispatch and strict validation.
  - They leave multi-hop diffusion and richer relations between regions to future work. We test that case, on small projects: news crosses many cells, and tasks depend on each other.
  - Tone: they report this openly. Present our work as the next step, not as a refutation.
- The question and the short answer, including the negative part, on the first page.
- Contributions.

### 2. Related work (1 page)

| Group | Works | Point to make |
|---|---|---|
| Fields for LLM agents | Rodriguez 2026; Mitra 2026; Dubey 2026 | Closest works. We add real dependencies, a travelling wave, lost communications, and parallel rivals without a field |
| Fields against messages, before LLMs | Weyns et al. 2008; Weyns and Holvoet 2007 | They suggested message loss as the favourable case, but tested loss only on the field |
| Stigmergy and field computing | Parunak et al. 2002; Mamei et al. 2004; Viroli et al. 2019 | Origin of the idea |
| Revising work midway | REVISE 2026; Li et al. 2026; Mokhov et al. 2018 | Why restarting the graph is not a strong enough rival |
| Shared lists and blackboards | DeLM 2026; Han and Zhang 2025; Salemi et al. 2025 | Same role as our updated list |
| Gossip and flooding | Demers et al. 1987; Birman 2007; Ni et al. 1999; Levis et al. 2004 (Trickle) | The rival that explains our result, known in networking for decades. Known remedies for its traffic exist |
| Acknowledged delivery | Saltzer et al. 1984; Zhou et al. 2026 | Why messages repeated until acknowledged are the natural baseline. Zhou et al. already show resubmission recovering lost messages between LLM agents |
| LLM agents under faulty communication | Ullah et al. 2026; Zhou et al. 2026; Iannoli et al. 2026; MAS-FIRE 2026; AgentChaos 2026 | They already test loss, redundancy and gossip with LLM agents, but not a field. Ullah et al. compare who decides: all their teams share news by the same rebroadcast. Zhou et al. inject one chosen fault into a fixed chain of roles. We compare how the news travels, under random loss, between dependent tasks |
| Gossip as a wave | Klein et al. 2010; Brunet and Derrida | Reaction-diffusion equations already describe epidemic message spreading |

### 3. The field (1.5 pages)

- Tasks sit at random places on a periodic 32 × 32 grid. Each declares which tasks it waits for.
- One news channel per task. The wave (Fisher-KPP type, repeated on each level):
  ∂Φ/∂t = D ∇²Φ + ρ s (1 − s), with s = Φ − ⌊Φ⌋
- State what the formula hides: decay is compensated in this layer, and excesses below 0.02 are cancelled.
- A task grows where all the news it waits for has arrived; above a threshold an agent is activated, and the agent's work changes the field.
- Revisions: odd level = ready, even level = being redone.
- Growth rule: hand-written, or a 345-parameter network trained by trial and error on simulated agents.
- **Say plainly what is not used:** the general interaction term K, N_θ of the core was never trained and has no effect here; advection plays no role in tests 8 and 10.
- *Figure 1:* the wave spreading from a finished task and starting its successor (4 snapshots).

### 4. Experimental setup (0.75 page)

- Projects: 9 tasks, each needing the actual output of earlier ones, checked by a program. In tests 7, 8 and 10 the client changes one decision midway.
- Agents: `qwen3.5:9b`, run locally. Answers are saved, so every system gets the same answer to the same request and attempt.
- Measures: LLM calls, completion time in task durations, communications sent.
- Statistics: paired differences per project, 95% confidence intervals, no correction for multiple comparisons.
- *Table 1:* the systems, who decides, and what each one must know.
- Shared assumption: dependencies are declared. The field removes the controller, not that information.

### 5. Results (2.25 pages)

**5.1 Dependencies (RQ1).** *Table 2,* 100 projects, difference from the ideal graph:

| System | Completed | Calls | Extra calls |
|---|---|---|---|
| Ideal graph | 100% | 10.20 | |
| Field, learned rule | 100% | 10.38 | +0.18 ± 0.09 |
| Field, hand-written rule | 100% | 10.71 | +0.51 ± 0.13 |
| Random | 100% | 22.46 | +12.26 ± 2.08 |

**5.2 A change midway (RQ2).** One task at a time, 99 projects: the field needs 1.30 ± 0.40 fewer calls than restarting the graph, and 0.66 ± 0.34 more than the updated list.

**5.3 Parallel work (RQ3).** *Figure 2:* extra calls and extra time of the field over direct messages, against task duration. Three agents, 98 projects:

| Task duration | Extra calls | Extra time (task durations) |
|---|---|---|
| 15 steps | +0.72 ± 0.24 | +4.54 ± 0.35 |
| 55 steps (measured on our machine) | +0.82 ± 0.20 | +1.29 ± 0.11 |
| 200 steps | +0.45 ± 0.15 | +0.38 ± 0.04 |
| 500 steps | +0.39 ± 0.14 | +0.16 ± 0.03 |

Report the exception too: with 1-step tasks the field makes fewer calls (−0.83 ± 0.39) but takes about 11 times as long.

**5.4 Lost communications (RQ4).** *Figure 3:* projects completed, and time, against loss rate. *Table 3,* 55-step tasks, 50% loss, 98 feasible projects:

| System | Completed | Calls | Time | Field: extra calls | Field: extra time | Communications |
|---|---|---|---|---|---|---|
| Direct messages, sent once | 1 | – | – | – | – | – |
| Repeated until acknowledged | 98 | 14.15 | 6.91 | +0.81 ± 0.20 | +1.45 ± 0.14 | 106 |
| Repeated, 30 steps late | 98 | 14.18 | 13.73 | +0.78 ± 0.23 | −5.37 ± 0.62 | 77 |
| Relayed cell by cell | 98 | 14.69 | 10.63 | +0.27 ± 0.14 | −2.27 ± 0.17 | 1.8 thousand |
| Gossip | 98 | 14.51 | 7.86 | +0.45 ± 0.14 | +0.50 ± 0.12 | 1.8 million |
| Field | 98 | 14.96 | 8.36 | | | 1.9 million |

- The success criterion was written before the run, and was not met against repeated messages at normal speed. It did not say whether the slow variant counted.
- Relayed messages and gossip were **added after seeing the first results**. Say so in the text, not in a footnote.
- Gossip beats the field in calls and in time in all 8 combinations of loss and duration.

**5.5 Tuning the wave (RQ5).** *Table 4,* 55-step tasks, no loss, 98 feasible projects. "Cover" is the number of steps the wave alone needs to reach every cell; gossip needs 24:

| Wave (D, ρ) | Cover | Extra calls over messages | Extra time over messages | Extra calls over gossip | Extra time over gossip |
|---|---|---|---|---|---|
| 0.05, 0.35 | 129 | +0.97 ± 0.24 | +2.03 ± 0.18 | +0.63 ± 0.19 | +1.15 ± 0.17 |
| 0.10, 0.70 (used elsewhere) | 65 | +0.82 ± 0.20 | +1.29 ± 0.11 | +0.48 ± 0.16 | +0.41 ± 0.09 |
| 0.12, 0.60, cut-off 0.002 (fastest that always finishes) | 53 | +0.78 ± 0.20 | +1.16 ± 0.09 | +0.44 ± 0.17 | +0.28 ± 0.07 |
| 0.14, 0.80 (completes only 77 of 98 at 30% loss) | 52 | +0.73 ± 0.20 | +1.13 ± 0.10 | +0.40 ± 0.15 | +0.25 ± 0.07 |
| 0.16, 0.60, cut-off 0.002 (completes 94 of 98) | 46 | +0.80 ± 0.20 | +1.08 ± 0.09 | +0.47 ± 0.16 | +0.20 ± 0.06 |

- The waves were chosen from the wave alone, before seeing any project, except (0.12, 0.60), added when the two fastest failed and chosen only on completion. Say so.
- The field costs more than both rivals, in calls and in time, in all 30 combinations of wave, loss and duration. Keeping the best of many waves on the same projects favours the field, so no confirmation run is needed for this negative result.
- Faster waves fail by climbing to the next level on their own: a false piece of news.

### 6. Why the field does not win (0.75 page)

- Its robustness is redundancy: every cell repeats everything at every step. Gossip keeps only that part. Two results on LLM agents agree:
  - Zhou et al. 2026: a second path saves the workflow, but only if the information has already reached it and the fault spares it. Resubmission takes success from 0% to 100% under non-delivery.
  - Ullah et al. 2026: with 30% independent loss no team's breach rate moves by more than 2 points (95% intervals of about ±12 to ±15). Our reading: they rebroadcast 10 times between decisions, so losing all ten on a link happens about 6 times in a million.
- **The same pattern in the closest field system:** in Rodriguez 2026 the benefit is credited to parallel dispatch and validation, not to propagation. In both studies what helps is not specific to the field. Say "not detected", not "no effect": their ablation has 30 trials per arm.
- **Our reading, to be labelled as such:** a reaction-diffusion equation is the *average* description of a gossip process (Klein et al. 2010 use one to predict message spreading; Parunak 2012, still to be read, places pheromone models between agents and mean-field equations). We run the description in place of the process, and pay for it in time.
- The ranking is what networking would predict: Birman 2007 argues that well-designed reliable delivery outperforms gossip at equal bandwidth.
- On this grid nothing can travel faster than one cell per step. Gossip reaches that limit without loss; the wave must also grow at each cell. Test 11 confirms it: the fastest wave that always finishes closes about a third of the time gap to gossip, and pushing further makes it unreliable.
- Expected objection: "your gossip wastes millions of communications". The field sends as many, and quieter versions such as Trickle are known. We did not test them, so give no numbers.
- Position carries no useful information here: placing similar tasks close together did not help (test 3). In the warehouses of Weyns et al., distance was a real cost.
- **Open conjecture, to be labelled as such:** a field may pay off when distance is physical, or when agents need a gradient and not just a yes/no signal. Rodriguez 2026 expects propagation to matter in much larger problems, where fixing one part breaks others. Our 9-task projects do not test that.

### 7. Limitations (0.5 page)

- Small projects (9 tasks), short tasks written by us, one LLM.
- One channel per task: as built, the field does not scale to hundreds of tasks.
- Rivals are our own implementations, not LangGraph or CrewAI.
- Loss is simulated as if each cell were a separate computer; our field runs in one program. Only independent losses were tested, not bursts, dead cells or neighbours out of reach. In Ullah et al. 2026 the clear damage comes from limited radio range (+18 points for the commander team, 95% CI +1 to +36); their burst result (+10, −6 to +26) is inconclusive.
- A message arrives intact or not at all. Altered or incomplete messages were not tested, and Zhou et al. 2026 find that these are the failures that go unnoticed.
- Of the field's parameters only the wave's were varied (D, ρ and the cut-off), not the task growth rate S or the activation threshold ε. The learned rule was not used in tests 8, 10 and 11.
- The client's request and the task outputs are never lost, for any system.

### 8. Conclusion (0.25 page)

- What the field does, what it costs, and the two rivals future field papers should include: acknowledged messages and gossip.

### Appendix (outside the page limit; reviewers need not read it)

- A. Wave stability, with derivation: 8D + ρ < 2 where decay is compensated (tests 8, 10, 11), 8D + ρ − λ < 2 elsewhere. Add the stricter empirical limit from test 11, beyond which the wave overshoots a level and climbs on its own.
- B. All loss rates and durations of tests 10 and 11.
- C. What else did not help: advection against a random jump (test 2), shared experience (test 4), inferred dependencies (test 9).
- D. Training of the growth rule. E. Prompts and example tasks. F. Results corrected along the way.

## Claims to avoid

- "First field for coordinating LLM agents" or "first PDE applied to LLM agents".
- "First test of LLM agents with lost communications" (Zhou et al. 2026, Ullah et al. 2026; read MAS-FIRE 2026 to check), "first gossip between LLM agents" (Iannoli et al. 2026) or "first to resend lost messages between LLM agents" (Zhou et al. 2026).
- Paired starts or published model answers as a novelty: Ullah et al. 2026 do both.
- "Rodriguez's field does not work": it wins its comparison. The open question is which part of it wins.
- "Bursts hurt more than independent losses", citing Ullah et al. 2026: their intervals include zero.
- "Gossip" without a definition. Ours contacts all four neighbours at every step, with no random choice: call it "repeated flooding (a deterministic form of gossip)" at first use.
- "More efficient" or "more robust" without naming the rival.
- "No dependency graph needed": dependencies are declared by each task.
- "Learned dynamics": only the small growth rule was trained.

## Before writing

**Required**
1. Clear the right to publish, the license and the author list with the professor and the employer.
2. Read in full the closest papers listed in [`LETTERATURA.md`](../experiments/LETTERATURA.md). Done on 29 December 2026: Rodriguez (version 4), Ullah et al., Zhou et al. Still to read: Mitra, Dubey, Weyns et al., REVISE, and MAS-FIRE, AgentChaos and Parunak 2012 if we cite them. Check again for a newer version of Rodriguez before submission.
3. ~~Search the literature on gossip and flooding.~~ Done on 29 December 2026: see "Il passaparola" in `LETTERATURA.md`. Repeat it just before submission: new work on LLM agents appears every month.
4. ~~Vary the wave parameters (D, ρ) in tests 8 and 10.~~ Done on 29 December 2026: test 11.
5. Redo and save the numbers that `RISULTATI.md` marks as missing from the data, or leave them out.

**Useful, if time allows**
- The task growth rate S and the activation threshold ε: the next tuning objection, now that the wave is covered.
- The learned rule in tests 8 and 10, which would also strengthen the link with a workshop on learning agents.
- Lossy communications for the central list, with acknowledgements.
- Projects with more than 9 tasks.

## Submission checklist (ALA 2027)

- Double-blind: no author names, no link to the GitHub repository. Upload an anonymised copy of code and data as supplementary material.
- The repository is currently public under the author's account. Keep this outline and the title out of it until reviews are over, or make it private.
- LaTeX, ACM format from the AAMAS template, with ALA's own copyright block.
- Every author needs an OpenReview profile, and at least one must volunteer as a reviewer.
- One author must register and present in person in Hanoi, 3-4 May 2027.
- **AI use.** The [AAMAS 2027 rules](https://warwick.ac.uk/fac/sci/dcs/aamas2027/guidelines-and-policies/instructions/) allow AI tools for polishing text and for writing experiment code. If they contributed to hypotheses or experimental design, the paper or supplement must give details: tool, version and prompts. This applies here: Claude helped design and write the experiments, including tests 10 and 11 and the rivals and wave added along the way. AI-generated images are not allowed. ALA points to these instructions for formatting and does not say whether the AI rules apply too: follow them anyway, or ask the organisers.
