# Persistent GTM toolbox design

Status: implemented candidate. The design incorporates two independent plans, two fresh plan audits, and corrections found during implementation verification. Governing brief: [User intent](brief.md). The first end-to-end scenario is a synthetic sales desk. The reusable unit is the passage from an event, through a grounded recommendation, to human disposition and learning for another case.

## User experience and scope

A representative receives leads that may deserve a thoughtful follow-up. The standing outcome is to move qualified leads to grounded, reviewable follow-up with zero drafts for blocked leads. Measure work by qualified drafts, suppressions, deferred items, and reviewer dispositions across leads. An internal CLI can accept a fixture lead while a rep uses a local browser to review it. The browser and CLI show the same work ID and proposal version. A second representative sees their own records. An authenticated team observer sees redacted stage by opaque work ID and aggregate counts.

The workspace includes source fixtures, a standing goal, process instructions, the schema of the draft, and research. The local database holds authorized users, current evidence, inbox state, proposals, review records, and feedback revisions. A Codex session gets a prepared packet for one work item from that store. The model produces a proposal for local review. The local worker never calls a mail, CRM, or Slack action tool. No external integrations or hosted worker are required.

## Source transfer and foundations

LangChain's reports support contact-history checks, relationship-aware research, reason and source IDs beside the draft, per-rep learning from edits, reviewed handoffs, and proactive watches. The full product additionally depends on proprietary data access, operational config and private domain rules. The project uses its design, not production internals. Read the three public GTM reports and the versioned sample in the [upstream catalog](../research/04-upstream-examples.md).

The existing `examples/gtm/run.py` is proven to call Codex through the existing ChatGPT login and return structured output. Reuse the CLI transport. Give the toolbox an explicit draft or recheck result contract, with timing and budget enforced by code. SQLite and POSIX process locks were exercised by both preparatory labs. The integrated workspace is new because it must represent durable feedback, evidence, identity and approval together. The LangGraph lab remains the comparison for arbitrary graph checkpointing. This runtime needs only a small explicit work state machine.

## Workspace and inputs

- `toolbox/context/` holds the goal and workflow instructions. The synthetic source records start from the existing GTM examples. For each turn, select the account records and owner lessons, load the goal and playbook bytes, and seal the canonical packet with one SHA-256 digest. Record the actual packet, including source and memory revisions and the instruction bytes and hashes. Retrieve a single work packet, never the database or model credentials.
- `toolbox/state.py` owns SQLite transactions and queries. Stable IDs connect case, trigger, proposal, edits and feedback.
- `toolbox/__main__.py` provides explicit init, worker, status, and review commands. The foreground watch process is responsible for automatic wakes. Status exposes pending work, next wake and recent errors. Shutdown preserves durable state. A sleeping host does no work until the worker returns. `toolbox/web.py` serves the local review page and JSON over a distinct transport, delegating to the same typed state operations.
- `toolbox/verify.py` drives the CLI and HTTP service using independent processes and fresh data. It checks behavior with a deterministic renderer, then repeats the main pathway with a real Codex session and records the observed assessments.

## Authority model

Initialization is an operator action. It creates per-principal random tokens and prints them once. Store only hashes in the SQLite file. Local CLI and HTTP operations authenticate tokens to obtain the actor. The raw actor field in a payload confers no permissions. Alice and Bob are independent reps. A read-only team actor can get aggregate counts. A worker is a trusted local process with its own audit identity and direct store access. Filesystem access to its database is within the local operator's trust boundary.

Evidence and drafts use the rep associated with the authoritative CRM fixture. An authenticated rep can create or review work only for that rep's account. The same rule applies on CLI and HTTP, including direct IDs and before reading source content. Proposal review binds the exact immutable proposal ID and actor. Another client submitting a conflicting second review receives a conflict. Missing contact history is a hold, and a recent colleague touch or open support issue is a terminal no-draft outcome for that event. Absence of a block must be positively supported before drafting.

## State, triggers, and failure cases

1. **Ingest.** Submission uses a stable event ID scoped to the authenticated actor, after an ownership check. The same ID with the same account returns the original work item. A changed payload is rejected. Durable intake immediately returns a work ID and reason status.
2. **Decide.** The worker claims ready work through SQLite, outside either client. It reads scoped history, support and current owner, plus account evidence and approved rep memory. Recent contact or support blockage is held immediately. With unknown required evidence, Codex can hold it or request one recheck and a bounded delay. Code denies a draft, checks the delay and records model origin. When the follow-up still lacks evidence the worker holds the case without another model call. On an eligible turn Codex returns a draft with a reason and evidence IDs.
3. **Draft.** A clean Codex CLI session verifies ChatGPT login in the same sanitized environment that runs the job. It clears API key and endpoint overrides, disables web and uses a read-only run directory. The worker validates nonempty content and required CRM and available meeting evidence IDs. This structural check is separate from human/independent checks that the text supports the cited facts. The worker finalizes only if the sealed packet still matches what the same scope sees in a fresh transaction. SQLite commits the draft, ready state and audit event together. One worker owns a database at a time under an OS lock, while authenticated clients can enqueue/read separately. On death a replacement worker can retry an unfinished claim. Model errors and stale packets consume the attempt budget. Re-execution can consume another subscription turn without creating another committed draft.
4. **Review.** A rep can approve, reject, or record a real edit of their own draft with an optional textual lesson. Preserve the original and actual edit. A lesson needs explicit activation by the authenticated rep and cites that exact originating proposal. Decision and lesson commit together. Check identical retries before checking current staleness, so a review can replay after its own lesson changes memory. A conflicting retry fails. After account or effective lesson evidence changes, label an older ready proposal stale and provide a path to start a fresh event. A revoked lesson stays in history and is absent from future packets. The browser serves loopback and writes only to the local store.
5. **Follow up.** Pending work survives a worker restart and a natural clock advance. An authenticated owner can update the source fixture without enqueueing another job. The scheduled turn re-reads the latest data and may issue a fresh draft. Later events still serve the same goal after any single case is done.

## Measures and acceptance

| Requirement | Proof required |
|---|---|
| Standing goal | Different lead events, same versioned job instructions. A duplicate delivery creates zero additional work items. |
| Workspace context | Change the local versioned playbook in a test workspace and see changed bytes and digest in a fresh packet while original history stays intact. A second workspace cannot read the first one's tokens, lessons, or proposals. |
| Always-on | Observe Codex request a wake for missing contact history. Stop the first worker, change the source without enqueuing, restart, and let the real clock trigger a valid draft. An unresolved case exhausts a single follow-up budget. |
| Better over time | In the real browser/HTTP review flow record an actual edit and lesson for Alice. A later eligible case gets that approved text. Compare the same scoped packet with memory excluded using a fresh Codex turn. Check source topic and explicit new wording. Check Bob and revoked controls. |
| Multiplayer and multi-surface | Create via CLI and retrieve or review the same IDs through loopback browser HTTP. Verify Alice, Bob and team credentials, direct ID guesses, unauthorized writes, and the redacted view of the same work ID. Exercise the browser form separately from HTTP integration checks. |
| Subscribed model | Save the CLI version and actual login mode. Run with real signed-in Codex using one task packet, document input and response. Keep deterministic and live proof labels distinct. |
| Recoverable and forkable | Kill a worker after a claim and prove retry limits. Exercise a changed packet while Codex is in flight. Leave pending approvals durable. Verify local test results from a fresh clone of the pushed MIT repository and exact remote head. |
| Handoff | The repo explains how to start a fresh workspace, inspect the real proof, continue the Flywheel, and open remaining work without chat context. |

Out of scope for prototype promotion are representative statistical validation, actual contact data, routed messages, enterprise SSO, service high availability, and LangChain product parity. Before real use, commission a data owner, target audience, actual permission model, and service uptime. External actions need explicit consent and durable receiver reconciliation.
