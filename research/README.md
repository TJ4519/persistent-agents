# Research notebook

Research snapshot dated 10 December 2026. For the direct answer on the design donor, start with [LangChain’s internal GTM Agent](06-langchain-gtm.md). Start at the top for the paper-to-code path. The evidence here ranges from published experiments to vendor documentation to tests run in this workspace. Each note says what kind of evidence a claim rests on.

1. [LangChain's white paper and the four tenets](01-white-paper.md). What the paper adds to its earlier ambient-agent proposal, and what would count as evidence for each tenet.
2. [Memory, feedback, and improvement](02-memory-and-learning.md). The path from a human correction to a different decision in a fresh run, with academic precedents and experimental controls.
3. [Wakeups, replay, authority, and observation](03-runtime-and-governance.md). What has to survive, what can run twice, and which identity can act.
4. [Open-source implementations at fixed revisions](04-upstream-examples.md). A source tour and reproduction entry points for the most useful comparisons.
5. [Lab observations and next experiments](05-lab-results.md). Actual outcomes, the limits of those observations, and the comparisons that would advance the research.
6. [The GTM Agent and its Codex port](06-langchain-gtm.md). The production workflow, public invariants, conditional auto-send, and what transfers into a local workspace.
7. [Integrated toolbox proof](07-toolbox-proof.md). The live Codex wake, scoped correction, real browser review, and failure controls.

## What we are trying to establish

Can an agent carry a justified improvement from one work item to the next while preserving who may act, what may be changed, and where to resume after failure? The paper gives a product architecture. The closest published studies generally isolate one dimension, such as memory retrieval, long coding sessions, or workflow replay. The local experiments isolate the two failures that are easiest to mistake for success in a demo. One is a note being written but never applied. The other is a workflow completing after recovery even though it performed its effect twice.

The reading followed the white paper's references into adjacent LangChain writings and its example repository, then branched into LangGraph implementation documentation, production workflow semantics, agent memory papers, and independent open-source systems. Vendor product claims and the capabilities of pinned source are independently labeled. The reading is a scoped technical survey of the mechanisms that bear on the two experiments.
