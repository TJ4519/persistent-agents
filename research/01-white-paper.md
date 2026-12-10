# What makes an agent persistent?

Harrison Chase's 8 December 2026 white paper describes an agent that retains a job after any particular run ends. Its account adds four product characteristics and three engineering questions about how behavior is designed, observed, and governed. The product recommendation in the latter sections is LangSmith Managed Agents. The architecture can be reasoned about independently of that purchase. [Building Persistent Agents](https://www.langchain.com/blog/building-persistent-agents).

| Tenet | What has to carry across runs | Small observable test |
|---|---|---|
| Goal-oriented | A standing responsibility and a decision about what work still advances it | Change the underlying evidence between wakes. The second run takes a different useful action. |
| Always-on | A pending event, timer, or approval independent of a single worker | Terminate the worker, change the input, and start another worker after the due time. The saved work is still actionable. |
| Improves over time | A lesson that a later run can discover and use in the right scope | Hold task and policy fixed, remove the lesson in a matched case, and compare the next decision. |
| Multiplayer and multi-surface | Durable work identity with caller- and audience-aware access | Carry one approval to a second client. Change the caller and verify the result is denied or scoped, even on the same thread. |

## Where the idea changed

LangChain's 2025 ambient-agent proposal shifts initiation from the chat box to incoming events. The email example already includes feedback and human review. The later white paper emphasizes ongoing ownership, self-scheduling, and continuity across people and surfaces. A filing agent that wakes for each form and completes it can be an excellent ambient workflow. A persistent filing agent would also track unmet obligations across items and choose or request the next useful follow-up. This is a difference in responsibility and how work is initiated, with an implementation continuum in between. [Introducing ambient agents](https://www.langchain.com/blog/introducing-ambient-agents).

A recurring goal can be well-bounded. For the lab, the agent handles cases one by one and aims to draft accurate release notes when evidence is sufficient. The persistent obligation lives across cases, while each run has a small outcome. A count of drafts alone would reward forwarding weak evidence. A case-level rubric should count drafts with verified support, missed qualified cases, time to resolution, and abstentions where evidence was insufficient. [Goal Engineering](https://www.langchain.com/blog/goal-engineering).

The paper's example about Actively clustering similar sales motions suggests a practical question when choosing the unit of ownership. Ask who can review the work, how quickly, and how far their judgment transfers. A preference for the length of a sales email may transfer across one rep's accounts. A product roadmap commitment transfers only over its stated scope and effective dates. A system that cannot represent that difference will eventually import a real correction into the wrong job. [Goal Engineering](https://www.langchain.com/blog/goal-engineering).

## From terms to machinery

- A **harness** decides what the model sees and how it uses actions. A skill, a bounded worker, and the selection of evidence or tools belong here. Two useful strategies are to keep large results somewhere the model can retrieve later and to load specialized instructions at the moment of use. The resulting output still needs a durable record separate from the prompt. [Anthropic on long-running harnesses](https://www.anthropic.com/research/effective-harnesses-for-long-running-agents).
- A **runtime** routes events to work, records the next step, and makes later work start. It also needs a concrete policy when a second request arrives during a run. Queueing, steering the active run, and cancelling are distinct choices. Shared conversation identity is not a grant of authority to act as an earlier participant. [LangGraph persistence](https://docs.langchain.com/oss/python/langgraph/persistence), [LangChain on company harnesses](https://www.langchain.com/blog/components-building-company-harness).
- An **execution environment** provides the files, programs, and allowed access with which work happens. A persistent output and its audit trail should be recoverable after the environment disappears. Anthropic's hosted design documents separate session, harness, and sandbox interfaces and illustrates why implementations need to be able to fail and evolve independently. [Scaling Managed Agents](https://www.anthropic.com/research/managed-agents).

The white paper's three engineering questions pull these boundaries together. Design decides what should happen. Observation needs to show the intermediate work and delayed outcome. Governance decides which operations an identity can perform, even if the model suggests otherwise. A polished final reply can conceal a bad action, and a successful policy denial can be an intended part of a good trajectory. [Building Persistent Agents](https://www.langchain.com/blog/building-persistent-agents).

## What the paper leaves open

The paper supplies an engineering framing and case studies. It does not provide a controlled cross-product benchmark for the complete architecture. Public case reports can identify mechanisms and show adoption, but usually cannot attribute a business outcome to one piece of the system. A model's long-task benchmark is another kind of measurement. METR's time horizon refers to benchmark task difficulty measured by typical human completion time at a specified success rate. It provides limited evidence about multiweek operational reliability or unstaffed availability. [METR on time-horizon limitations](https://metr.org/notes/2026-01-22-time-horizon-limitations/).

The strong experiment would keep the goal, environment, and model fixed and change one mechanism. Observe how the same task population changes under checkpointing, selective retrieval, reviewed promotion of lessons, and actor-aware enforcement. The local labs isolate two of those mechanisms. [Lab results](05-lab-results.md).
