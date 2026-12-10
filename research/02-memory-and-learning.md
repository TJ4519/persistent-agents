# How experience becomes a later decision

Four records serve different purposes. Last run's execution state helps resume that run. Evidence and outcomes tell us what happened. A lesson tells a future run what to take into account. A permission determines who may act. A record of an earlier decision is useful evidence even after that decision is superseded.

| Record | Example from the lab | Who interprets it |
|---|---|---|
| Working state | Release proposal and saved approval for thread `rel-42` | Workflow runtime |
| Evidence | Case status at the time an earlier worker decided | Reviewer, evaluator, or future task |
| Learned rule | Alice prefers release drafts only after evidence is verified | The policy or model in a future Alice case |
| Authority | The reviewer role may approve a cited correction | Deterministic gate at the write boundary |

## Prior work and what it shows

- CoALA organizes working, episodic, semantic, and procedural memory around a decision process that can take internal or external actions. The taxonomy describes what a record is for. It does not choose a storage medium or establish an outcome. One SQLite table can carry a procedural lesson and a file can be an episodic record. [Cognitive Architectures for Language Agents](https://arxiv.org/html/2309.02427v3).
- Generative Agents uses a stream of experiences, reflection, and retrieval to plan behavior in a simulated world. The ablations are evidence about which architectural pieces contributed to believable simulated behaviors. A production system also has to explain why an instruction should be trusted and when it should stop applying. [Generative Agents](https://arxiv.org/abs/2304.03442).
- MemGPT treats context as a managed resource. The agent can move information between in-context and external stores and recover older context with tools. Its evaluated tasks concern multi-session conversation and long documents. Choosing to retrieve an old note and approving it as reusable procedural guidance are distinct operations. [MemGPT](https://arxiv.org/html/2310.08560v2).
- Reflexion evaluates verbal feedback kept in an episodic buffer across attempts. It shows how a new attempt can use a textual lesson without updating weights. Transfer to a different user or open-ended operating goal needs independent tests. [Reflexion](https://arxiv.org/abs/2303.11366).
- LoCoMo probes long conversational histories using question answering, summarization, and dialogue generation. LongMemEval makes updating, abstention, and temporal reasoning explicit. These suggest matched stale-record and missing-record cases for a persistent workflow. A retrieved answer in dialogue is weaker evidence than an improved action in a new work item. [LoCoMo](https://arxiv.org/html/2402.17753v1), [LongMemEval](https://arxiv.org/html/2410.10813v2).
- Anthropic's coding harness hands off feature status, Git history, and a progress file to a fresh worker. In that setup, the usual evidence of continuity is a worker picking the right next feature and verifying it. A handoff can succeed even when future workers acquire no new skill. [Effective harnesses for long-running agents](https://www.anthropic.com/research/effective-harnesses-for-long-running-agents).

## Follow one correction all the way through

A release owner objects to a draft based on a lead. The earlier event records the evidence the system actually saw. The correction cites that event and has Alice's name on it. A reviewer activates the correction. A newly queued case provides the test of transfer. The worker selects the approved review scoped to Alice and passes the instruction to its decision policy. A later revocation changes the next decision and leaves the historical reason for the earlier decision intact.

A useful trace answers where the failure occurred. The reviewer might have approved the lesson but the new run never looked it up. The run might have looked it up under the wrong owner. The model might have received it and ignored it. The worker might have obeyed it and deferred a qualified case unnecessarily. Only the last two problems are reasoning or lesson-quality problems. Fixing the prompt first obscures the failed lookup or permission boundary. [How to Build Memory into AI Agents](https://www.langchain.com/blog/how-to-give-your-agent-memory).

A review job can propose useful changes from edits, facts discovered during work, or delayed outcomes. Store what the proposal cites and which work it may affect. Give stronger authority to an explicit owner correction than to a guess from a single edited sentence. When promoting a pattern to a team default, re-run unedited examples and judge the proposal under the new scope. Longer written memory can obscure the one lesson that matters. Consolidation helps only when the run still has the right lesson available and applied. [Letta on MemFS](https://docs.letta.com/concepts/memfs), [OpenClaw memory architecture](https://docs.openclaw.ai/concepts/memory-architecture).

## Tests that distinguish improvement from retrieval

1. Keep the source facts identical across cases. Compare no approved lesson, an approved lesson, and the same approved state with memory excluded from the decision.
2. Add the wrong owner, a revoked correction, and a real but irrelevant lesson as negative controls. Include authority in the case rubric.
3. Include verified news and absent evidence as controls. For a release desk, withholding an uncertain draft and drafting a supported one are both useful outcomes.
4. Track misses and downstream reviewer burden. A lesson that reduces edits by deferring too many items is worse even when a small demo looks better.
5. Save the selected source, memory revision, model or fixed policy, proposed action, and outcome. Match these records across runs before comparing a model change.

The release lab proves a specific mechanism with a fixed policy. The GTM proof exercises a live Codex draft using a pre-reviewed lesson. Neither measures long-run improvement over a representative workload. [Observed results](05-lab-results.md).
