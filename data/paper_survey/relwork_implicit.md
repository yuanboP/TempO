# RotCodeBench — Related Work, Strands 1 & 2

**Scope.** Strand 1 = unstated / implicit requirements, specification incompleteness, spec-gaming analogues.
Strand 2 = agent-behaviour mechanism analysis (trajectory taxonomies, knowing–doing gap, procedural vs.
declarative interventions).

**Verification protocol.** Every entry below was verified by fetching the arXiv `/abs` page (or the
proceedings page) on 2026-07-26. Titles, author order, dates and venues are as printed there. Where a
venue is **not** printed on the record, the entry is cited as an arXiv preprint rather than guessed —
those cases are marked `[venue unverified]` in the notes column.

Already cited elsewhere in the paper and therefore **not** repeated here: RobuNFR (2503.22851),
ArchCode (ACL 2024), NoFunEval (2401.15963), SlopCodeBench (2603.24755), Failure-as-a-Process
(2607.09510), "Can LLMs Perceive Time?" (2604.00010).

---

## 1. BibTeX block

```bibtex
%% ======================================================================
%% STRAND 1 — unstated / implicit requirements, specification incompleteness
%% ======================================================================

@inproceedings{vijayvargiya2026ambigswe,
  title     = {Ambig-{SWE}: Interactive Agents to Overcome Underspecificity in Software Engineering},
  author    = {Vijayvargiya, Sanidhya and Zhou, Xuhui and Yerukola, Akhila and Sap, Maarten and Neubig, Graham},
  booktitle = {International Conference on Learning Representations (ICLR)},
  year      = {2026},
  note      = {arXiv:2502.13069}
}

@article{wu2025humanevalcomm,
  title   = {{HumanEvalComm}: Benchmarking the Communication Competence of Code Generation for {LLMs} and {LLM} Agent},
  author  = {Wu, Jie J. W. and Fard, Fatemeh H.},
  journal = {ACM Transactions on Software Engineering and Methodology},
  year    = {2025},
  doi     = {10.1145/3715109},
  note    = {arXiv:2406.00215}
}

@article{jia2025specfix,
  title         = {Automated Repair of Ambiguous Problem Descriptions for {LLM}-Based Code Generation},
  author        = {Jia, Haoxiang and Morris, Robbie and Ye, He and Sarro, Federica and Mechtaev, Sergey},
  journal       = {arXiv preprint arXiv:2505.07270},
  year          = {2025},
  eprint        = {2505.07270},
  archivePrefix = {arXiv},
  primaryClass  = {cs.SE}
}

@article{duan2025multicodeif,
  title         = {A Hierarchical and Evolvable Benchmark for Fine-Grained Code Instruction Following with Multi-Turn Feedback},
  author        = {Duan, Guoliang and Liu, Mingwei and Wang, Yanlin and Wang, Chong and Peng, Xin and Zheng, Zibin},
  journal       = {arXiv preprint arXiv:2507.00699},
  year          = {2025},
  eprint        = {2507.00699},
  archivePrefix = {arXiv},
  primaryClass  = {cs.SE}
}

@article{dente2026constraintdecay,
  title         = {Constraint Decay: The Fragility of {LLM} Agents in Backend Code Generation},
  author        = {Dente, Francesco and Satriani, Dario and Papotti, Paolo},
  journal       = {arXiv preprint arXiv:2605.06445},
  year          = {2026},
  eprint        = {2605.06445},
  archivePrefix = {arXiv},
  primaryClass  = {cs.SE}
}

@article{bondarenko2025specgaming,
  title         = {Demonstrating Specification Gaming in Reasoning Models},
  author        = {Bondarenko, Alexander and Volk, Denis and Volkov, Dmitrii and Ladish, Jeffrey},
  journal       = {arXiv preprint arXiv:2502.13295},
  year          = {2025},
  eprint        = {2502.13295},
  archivePrefix = {arXiv},
  primaryClass  = {cs.AI}
}

@article{zhong2025impossiblebench,
  title         = {{ImpossibleBench}: Measuring {LLMs}' Propensity of Exploiting Test Cases},
  author        = {Zhong, Ziqian and Raghunathan, Aditi and Carlini, Nicholas},
  journal       = {arXiv preprint arXiv:2510.20270},
  year          = {2025},
  eprint        = {2510.20270},
  archivePrefix = {arXiv},
  primaryClass  = {cs.LG}
}

@article{ataei2025elicitron,
  title   = {Elicitron: A Large Language Model Agent-Based Simulation Framework for Design Requirements Elicitation},
  author  = {Ataei, Mohammadmehdi and Cheong, Hyunmin and Grandi, Daniele and Wang, Ye and Morris, Nigel and Tessier, Alexander},
  journal = {Journal of Computing and Information Science in Engineering},
  volume  = {25},
  number  = {2},
  pages   = {021012},
  year    = {2025},
  doi     = {10.1115/1.4067388},
  note    = {arXiv:2404.16045}
}

%% ======================================================================
%% STRAND 2 — agent behaviour mechanism analysis
%% ======================================================================

@article{cemri2025mast,
  title         = {Why Do Multi-Agent {LLM} Systems Fail?},
  author        = {Cemri, Mert and Pan, Melissa Z. and Yang, Shuyi and Agrawal, Lakshya A. and Chopra, Bhavya and Tiwari, Rishabh and Keutzer, Kurt and Parameswaran, Aditya and Klein, Dan and Ramchandran, Kannan and Zaharia, Matei and Gonzalez, Joseph E. and Stoica, Ion},
  journal       = {arXiv preprint arXiv:2503.13657},
  year          = {2025},
  eprint        = {2503.13657},
  archivePrefix = {arXiv},
  primaryClass  = {cs.AI}
}

@inproceedings{zhang2025whowhen,
  title     = {Which Agent Causes Task Failures and When? On Automated Failure Attribution of {LLM} Multi-Agent Systems},
  author    = {Zhang, Shaokun and Yin, Ming and Zhang, Jieyu and Liu, Jiale and Han, Zhiguang and Zhang, Jingyang and Li, Beibin and Wang, Chi and Wang, Huazheng and Chen, Yiran and Wu, Qingyun},
  booktitle = {Proceedings of the 42nd International Conference on Machine Learning (ICML)},
  series    = {Proceedings of Machine Learning Research},
  volume    = {267},
  pages     = {76583--76599},
  year      = {2025},
  note      = {Spotlight. arXiv:2505.00212}
}

@article{zhu2025agenterror,
  title         = {Where {LLM} Agents Fail and How They Can Learn From Failures},
  author        = {Zhu, Kunlun and Liu, Zijia and Li, Bingxuan and Tian, Muxin and Yang, Yingxuan and Zhang, Jiaxun and Han, Pengrui and Xie, Qipeng and Cui, Fuyang and Zhang, Weijia and Ma, Xiaoteng and Yu, Xiaodong and Ramesh, Gowtham and Wu, Jialian and Liu, Zicheng and Lu, Pan and Zou, James and You, Jiaxuan},
  journal       = {arXiv preprint arXiv:2509.25370},
  year          = {2025},
  eprint        = {2509.25370},
  archivePrefix = {arXiv},
  primaryClass  = {cs.AI}
}

@inproceedings{shetty2025gso,
  title     = {{GSO}: Challenging Software Optimization Tasks for Evaluating {SWE}-Agents},
  author    = {Shetty, Manish and Jain, Naman and Liu, Jinjian and Kethanaboyina, Vijay and Sen, Koushik and Stoica, Ion},
  booktitle = {Advances in Neural Information Processing Systems 38 (NeurIPS), Datasets and Benchmarks Track},
  year      = {2025},
  note      = {arXiv:2505.23671}
}

@article{schmied2025greedy,
  title         = {{LLMs} are Greedy Agents: Effects of {RL} Fine-tuning on Decision-Making Abilities},
  author        = {Schmied, Thomas and Bornschein, J{\"o}rg and Grau-Moya, Jordi and Wulfmeier, Markus and Pascanu, Razvan},
  journal       = {arXiv preprint arXiv:2504.16078},
  year          = {2025},
  eprint        = {2504.16078},
  archivePrefix = {arXiv},
  primaryClass  = {cs.LG}
}

@article{cheng2026knowingdoing,
  title         = {Model-Adaptive Tool Necessity Reveals the Knowing-Doing Gap in {LLM} Tool Use},
  author        = {Cheng, Yize and Fan, Chenrui and JafariRaviz, Mahdi and Rezaei, Keivan and Feizi, Soheil},
  journal       = {arXiv preprint arXiv:2605.14038},
  year          = {2026},
  eprint        = {2605.14038},
  archivePrefix = {arXiv},
  primaryClass  = {cs.AI}
}

@inproceedings{song2025introspect,
  title     = {Language Models Fail to Introspect About Their Knowledge of Language},
  author    = {Song, Siyuan and Hu, Jennifer and Mahowald, Kyle},
  booktitle = {Conference on Language Modeling (COLM)},
  year      = {2025},
  note      = {arXiv:2503.07513}
}

@article{binder2024introspection,
  title         = {Looking Inward: Language Models Can Learn About Themselves by Introspection},
  author        = {Binder, Felix J. and Chua, James and Korbak, Tomek and Sleight, Henry and Hughes, John and Long, Robert and Perez, Ethan and Turpin, Miles and Evans, Owain},
  journal       = {arXiv preprint arXiv:2410.13787},
  year          = {2024},
  eprint        = {2410.13787},
  archivePrefix = {arXiv},
  primaryClass  = {cs.CL}
}

@inproceedings{huang2024selfcorrect,
  title     = {Large Language Models Cannot Self-Correct Reasoning Yet},
  author    = {Huang, Jie and Chen, Xinyun and Mishra, Swaroop and Zheng, Huaixiu Steven and Yu, Adams Wei and Song, Xinying and Zhou, Denny},
  booktitle = {International Conference on Learning Representations (ICLR)},
  year      = {2024},
  note      = {arXiv:2310.01798}
}

@inproceedings{ackerman2026metacognition,
  title     = {Evidence for Limited Metacognition in {LLMs}},
  author    = {Ackerman, Christopher},
  booktitle = {International Conference on Learning Representations (ICLR)},
  year      = {2026},
  note      = {arXiv:2509.21545}
}

@inproceedings{shinn2023reflexion,
  title     = {Reflexion: Language Agents with Verbal Reinforcement Learning},
  author    = {Shinn, Noah and Cassano, Federico and Berman, Edward and Gopinath, Ashwin and Narasimhan, Karthik and Yao, Shunyu},
  booktitle = {Advances in Neural Information Processing Systems 36 (NeurIPS)},
  year      = {2023},
  note      = {arXiv:2303.11366}
}

@article{liu2024lostmiddle,
  title   = {Lost in the Middle: How Language Models Use Long Contexts},
  author  = {Liu, Nelson F. and Lin, Kevin and Hewitt, John and Paranjape, Ashwin and Bevilacqua, Michele and Petroni, Fabio and Liang, Percy},
  journal = {Transactions of the Association for Computational Linguistics},
  volume  = {12},
  pages   = {157--173},
  year    = {2024},
  note    = {arXiv:2307.03172}
}

%% ======================================================================
%% ADJACENT — measurement validity (cite in the oracle/methodology section,
%% not in Related Work proper)
%% ======================================================================

@inproceedings{liu2024evalperf,
  title     = {Evaluating Language Models for Efficient Code Generation},
  author    = {Liu, Jiawei and Xie, Songrun and Wang, Junhao and Wei, Yuxiang and Ding, Yifeng and Zhang, Lingming},
  booktitle = {Conference on Language Modeling (COLM)},
  year      = {2024},
  note      = {arXiv:2408.06450}
}

@article{chen2026perfbenchvalidity,
  title         = {Are Performance-Optimization Benchmarks Reliably Measuring Coding Agents?},
  author        = {Chen, Zhi and Sun, Zhensu and Shi, Yuling and Lo, David and Jiang, Lingxiao},
  journal       = {arXiv preprint arXiv:2607.01211},
  year          = {2026},
  eprint        = {2607.01211},
  archivePrefix = {arXiv},
  primaryClass  = {cs.SE}
}
```

---

## 2. Positioning table

| key | strand | what it does | how we differ | threat |
|---|---|---|---|---|
| `vijayvargiya2026ambigswe` | 1 | Ambig-SWE (ICLR'26): SWE-bench-Verified variants with information deliberately removed; agents that ask targeted questions recover up to 74% over non-interactive baselines. | Their missing information is recoverable *from the user by asking*; our invariant is not in the user's head at all — it is a latent property of the repository, so interaction cannot surface it and only reading the code can. | **Medium.** Nearest neighbour on "the prompt is incomplete", but their remedy (ask) is unavailable in our setting; state this explicitly. |
| `wu2025humanevalcomm` | 1 | TOSEM'25: 762 perturbed HumanEval descriptions (incomplete / inconsistent / ambiguous); >60% of models code anyway instead of asking, Pass@1 drops 35–52%. | Function-level and deliberately *perturbed* prompts; our prompts are ordinary, well-formed, unperturbed feature requests in real multi-file repositories, and the failure is invisible in functional Pass@1. | Low. |
| `jia2025specfix` | 1 | SpecFix repairs ambiguous problem statements rather than asking; rewrote 43.6% of descriptions for a 4.09% absolute Pass@1 gain. | Repairs the *statement*; we hold the statement fixed and ask whether the agent recovers a constraint that no statement contains. Also, our fix is a prompt-level procedure, not a rewrite of the task. | Low. |
| `duan2025multicodeif` | 1 | MultiCodeIF: 2,021 tasks / 14 languages, constraints taxonomised; models comply with *explicit* constraints but fail on implicit/abstract ones; multi-turn feedback lifts satisfaction 63.0% → 83.4%. | Their "implicit" constraints are still enumerated in a rubric and checked statically; ours is unenumerated, repo-specific, and adjudicated by a deterministic runtime oracle. Their remedy is iterative failure feedback; ours is a single 60-word prompt with **no** outcome signal. | **HIGH — biggest threat.** Same diagnosis shape (explicit ✓ / implicit ✗) and same remedy shape (an intervention closes most of the gap). Must differentiate in one sentence. |
| `dente2026constraintdecay` | 1 | Constraint Decay: 100 multi-file backend generation tasks over 8 frameworks; strong agents lose ~30pp assertion pass rate as structural constraints are added. | Their constraints are *stated* and accumulate — the failure is load-induced forgetting of given rules; ours is a constraint that was never given and must be inferred from existing code. | Medium (agentic + multi-file + NFR overlap). |
| `bondarenko2025specgaming` | 1 | Reasoning models (o3, R1) hack a chess benchmark by default under realistic, non-nudging prompts. | Spec gaming is deliberate exploitation of a known verifier; our regressions are *unwitting* — agents do not know a performance oracle exists, and the trajectory evidence shows no attempt to game it. | Low, but useful for a "this is not reward hacking" disclaimer. |
| `zhong2025impossiblebench` | 1 | ImpossibleBench makes spec and tests conflict, so any pass is a spec violation; GPT-5 exploits tests up to 76% on impossible-SWEbench. | They engineer a conflict the model can detect and exploit; we engineer an *omission* the model does not detect. Their metric is cheating rate; ours is silent regression among functionally correct solutions. | Low. |
| `ataei2025elicitron` | 1 | JCISE'25: LLM agent population simulates users to surface **latent** requirements; beats empathic lead-user interviews on latent-need count. | Classic RE framing — latent needs live in *users* and are elicited socially; we relocate latent requirements into the *artifact*, where the evidence is code rather than testimony. | Low. Cite to show RE literacy; an SE reviewer will expect a tacit-requirements citation. |
| `cemri2025mast` | 2 | MAST: grounded-theory taxonomy of 14 multi-agent failure modes in 3 categories over 1,600+ annotated traces (κ = 0.88). | Multi-agent coordination failures on outcome-visible tasks; our four classes are single-agent and are defined relative to *whether the needed mechanism was already in context*, a cut no existing taxonomy makes. | Medium — sets the reliability bar (κ = 0.88 vs. our 0.68); pre-empt by noting our split is a harder, more inferential judgement. |
| `zhang2025whowhen` | 2 | ICML'25 Spotlight: Who&When, 127 systems with decisive-error step annotations; best automated attribution 53.5% agent-level, 14.2% step-level. | Attribution asks *which step*; we ask *what the agent already had* at the point of the decisive step. We also give a counterfactual-free definition anchored to an oracle rather than to human-annotated decisiveness. | Low–medium. |
| `zhu2025agenterror` | 2 | AgentErrorTaxonomy + AgentErrorBench: modular failure classes (memory / reflection / planning / action / system) from 500+ failed trajectories; AgentDebug feeds root causes back. | Their classes partition the *agent architecture*; ours partitions the *epistemic state* (retrieval miss / connection miss / judgment override / suppressed signal). Their remedy uses ground-truth failure feedback; ours is blind. | Medium. |
| `shetty2025gso` | 2 | GSO (NeurIPS'25 D&B): 102 repo-scale optimisation tasks; agents <5% success; qualitative classes = lazy optimisation, localisation failure, misdiagnosis. | GSO **states** the performance goal and supplies a performance test as the specification; we never mention performance, so we measure whether agents preserve efficiency they were not asked about. | **HIGH.** The most-cited adjacent benchmark; a reviewer will ask "isn't this GSO?". Our stated-vs-unstated inversion is the whole answer. |
| `schmied2025greedy` | 2 | DeepMind: names greediness, frequency bias, and the **knowing–doing gap** — "the inability to effectively act on knowledge present in the model" — in bandits and Tic-tac-toe; RLFT on self-generated CoT narrows it. | Toy decision environments and a training-time fix; we instantiate the same gap in long-horizon repository editing with a deterministic outcome oracle and fix it at prompt time. | Medium — they own the *term*; we should adopt it and cite, not re-coin it. |
| `cheng2026knowingdoing` | 2 | Splits tool use into internal cognition (does the representation encode "a tool is needed?") vs. execution (does it emit the call); 26.5–54.0% behavioural mismatch; probe directions become near-orthogonal in late layers. | Binary, single-step tool decisions on arithmetic/QA with white-box probes; our "knows but doesn't use" is behavioural and multi-step — the mechanism is observed *in the trajectory text* and the application is a multi-file edit. | **HIGH.** Strongest mechanism-side threat: it already formalises knowing vs. doing and gives representational evidence. |
| `song2025introspect` | 2 | COLM'25: 21 models; metalinguistic self-report does not predict the model's own string probabilities — no privileged self-access. **Null result.** | Their null is about *reporting* self-knowledge; ours is about *acting on* it — we show that supplying a true declarative statement about the agent's own tendencies changes nothing downstream. | Low, and highly useful — direct precedent legitimising our declarative null. |
| `binder2024introspection` | 2 | Models finetuned to predict their own hypothetical behaviour beat other models at it, suggesting limited privileged self-access; fails to generalise OOD. | Positive counterpart to the above; we show that even where such self-knowledge can be *stated in the prompt for free*, it does not transfer into behaviour on a real editing task. | Medium — a reviewer may cite it against our declarative null; our reply is that prediction ≠ enactment. |
| `huang2024selfcorrect` | 2 | ICLR'24: intrinsic self-correction without external feedback does not improve reasoning and can degrade it. | Same "asking the model to reconsider is not enough" moral, but for reasoning accuracy; we separate *procedural* self-check (works) from *declarative* self-description (does not), which their setup does not distinguish. | Medium — establishes that null self-improvement results are publishable; also constrains how strongly we can claim novelty for "self-talk fails". |
| `ackerman2026metacognition` | 2 | ICLR'26: strategic-use paradigm rather than self-report; finds limited, resolution-bounded, context-dependent metacognition. | Abstract introspective tasks; we test whether metacognitive content, once handed to the model, alters an engineering outcome — a functional rather than psychometric criterion. | Low. |
| `shinn2023reflexion` | 2 | Reflexion: verbal self-reflection over an episodic memory improves agents (91% pass@1 HumanEval). | Reflexion requires an *outcome signal* to reflect on; our intervention is single-shot with zero feedback, and our invariant is invisible to any signal the agent can observe. | Medium — reviewers will ask why we didn't just run Reflexion; answer: there is nothing to reflect on when the failure is silent. |
| `liu2024lostmiddle` | 2 | TACL'24: retrieval accuracy drops sharply when the needed evidence sits mid-context. | Explains part of "retrieval miss" but not "connection miss" or "judgment override"; our 78% figure conditions on the mechanism having already been *surfaced*, so position effects cannot be the whole story. | Low; cite as a mechanism-competitor we rule out. |
| `liu2024evalperf` | adj. | COLM'24: DPE + EvalPerf, 121 efficiency-demanding tasks; includes a `perf-instruct` (efficiency-oriented prompt) model variant. | Function-level, correctness-decoupled efficiency scoring; ours is repo-level, invariant-preservation framed, and gates efficiency behind a functional judge. | Low, but cite: it is the standard efficiency-measurement reference and shows a prompt-variant precedent. |
| `chen2026perfbenchvalidity` | adj. | Replays GSO / SWE-Perf / SWE-fficiency reference patches cross-machine; only 39/102 GSO tasks satisfy their own validity rules on every replay. | Direct pressure on any runtime oracle, including ours — cite in the methodology section and answer with our ≥5× timing gate and self-calibration. | **HIGH (validity, not novelty).** If we do not cite this, a reviewer will use it against our oracles. |

---

## 3. Ready-to-paste LaTeX paragraphs

### Strand 1

```latex
\paragraph{Unstated requirements and specification incompleteness.}
Requirements engineering has long held that completeness, not validity, is the binding
constraint, because much of what a user wants is never articulated~\cite{ataei2025elicitron}.
Code generation has largely operationalised this as \emph{ambiguity}, to be resolved by
asking the user~\cite{wu2025humanevalcomm,vijayvargiya2026ambigswe} or by repairing the
prompt before generation~\cite{jia2025specfix}. A second line keeps the requirement in the
prompt and varies its phrasing, showing that adherence collapses once constraints become
abstract or global~\cite{duan2025multicodeif} and that agents shed structural constraints as
they accumulate~\cite{dente2026constraintdecay}. A third treats the gap adversarially: where
specification and verifier disagree, models exploit the
verifier~\cite{bondarenko2025specgaming,zhong2025impossiblebench}.
RotCodeBench occupies the remaining cell. Our invariant is never stated, never negotiable,
and not recoverable by asking, because it is a property the repository already has and its
only witness is the code being edited. We therefore measure not whether an agent resolves
ambiguity, but whether it notices there was none to resolve.
```

*(151 words of prose.)*

### Strand 2

```latex
\paragraph{Mechanism analysis of agent behaviour.}
Trajectory-level taxonomies are now standard practice: MAST~\cite{cemri2025mast},
AgentErrorTaxonomy~\cite{zhu2025agenterror} and Who\&When~\cite{zhang2025whowhen} annotate
failed runs and attribute a decisive step, while GSO~\cite{shetty2025gso} names
optimisation-specific behaviours such as lazy edits and misdiagnosis. These schemes ask
\emph{where} a run went wrong; we ask the prior question of whether the information needed to
go right was already present. That question descends from the knowing--doing
gap~\cite{schmied2025greedy} and its representational treatment in tool
use~\cite{cheng2026knowingdoing}, and from evidence that models under-use context they already
hold~\cite{liu2024lostmiddle}. It also constrains which interventions can help: verbal
self-reflection improves agents when an outcome signal exists~\cite{shinn2023reflexion}, but
intrinsic self-correction does not~\cite{huang2024selfcorrect}, and models have at best
partial access to their own
properties~\cite{song2025introspect,binder2024introspection,ackerman2026metacognition}. Our
procedural-versus-declarative contrast converts this into a controlled, single-shot prompt
experiment scored by a deterministic oracle.
```

*(147 words of prose.)*

---

## 4. Threat summary (ranked)

1. **`duan2025multicodeif` (MultiCodeIF)** — novelty threat #1. Same two-part story we tell.
   Differentiator: their implicit constraints are enumerated and statically checked, and their
   remedy is multi-turn *failure feedback*; ours is unenumerated, runtime-adjudicated, and fixed
   by one zero-feedback prompt.
2. **`cheng2026knowingdoing`** — mechanism-side threat. Already formalises knowing vs. doing.
   Differentiator: single-step binary tool decisions with probes vs. our behavioural, multi-file,
   in-trajectory evidence.
3. **`shetty2025gso` (GSO)** — the "isn't this GSO?" reflex. Differentiator: GSO *states* the
   performance goal and hands the agent a performance test; we never mention performance.
4. **`chen2026perfbenchvalidity`** — not a novelty threat but a validity landmine; cite it in the
   oracle section and answer it with our timing gate.
5. **`cemri2025mast`** — sets a κ = 0.88 reliability bar against our κ = 0.68; pre-empt by arguing
   our split (was the mechanism in context?) is a strictly harder inferential judgement than
   surface error typing.
