# Wakeups, replay, authority, and observation

The point of durable execution is that process death does not erase a job, a decision, or the next step. The point of a scheduler is that the next step gets picked up when it becomes useful. You can put either behind an agent. A worker that sleeps through an outage needs the next wake-up and the work itself stored outside its process. [Temporal durable execution](https://docs.temporal.io/durable-execution), [LangGraph persistence](https://docs.langchain.com/oss/python/langgraph/persistence).

## What wakes the agent?

| Source | Example | Control to specify |
|---|---|---|
| External event | CRM creates a lead or a teammate submits a review | Authenticate sender, form a stable event ID, persist before acknowledging |
| Fixed schedule | Produce a Monday account brief | Define timezone, missed-run policy, and what a duplicate tick means |
| Agent-requested timer | Check a deferred case again in ten minutes | Limit horizon and count, record owner and purpose, support cancellation and reauthorization |
| Heartbeat | Revisit a standing set of priorities | Decide who owns the checklist, how often it runs, and when silence is successful |

The goal lab combines event and timer in one inbox to make their relationship inspectable. Its worker claims a due event via a consistent commit, and it changes the queue and draft together in one local transaction. The agent can recheck once. In a hosted runtime, a timer should carry an idempotency key and an expiry. A stale renewal timer should become a no-op if the renewal was completed by another path. [OpenClaw automation schedules](https://docs.openclaw.ai/automation/cron-jobs/schedules), [SQLite isolation](https://sqlite.org/isolation.html).

## What can run twice?

A persisted checkpoint allows the workflow to repeat the unfinished step. An email receiver, CRM API, or output store has its own idea of completion. Consider this sequence:

1. The workflow checkpoints a review for proposal 42.
2. A new worker records the draft with its stable proposal ID at the receiver.
3. The worker dies before marking the workflow node complete.
4. A third worker sees a pending record step. It invokes the same receiver operation for the same proposal.
5. A receiver with idempotency can return the effect it already recorded. The workflow finishes without a second draft.

LangGraph re-enters an interrupted node from its beginning on resume. Keeping a side effect after the interrupt and in a separate node helps reasoning about sequence, but retries still require an idempotent receiver. Temporal makes a comparable distinction between replayed orchestration and activity attempts that may repeat. A local transaction protects only mutations within that database. For a remote recipient, require an idempotency key with a compatible retention window or a reliable reconciliation path. Exactly one row here is a deliberately smaller claim than exactly-once delivery through every mail provider. [LangGraph interrupt rules](https://docs.langchain.com/oss/python/langgraph/interrupts#rules-of-interrupts), [Temporal activity definition](https://docs.temporal.io/activity-definition), [AWS on idempotent APIs](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/).

## Which identity is in force?

A thread ID identifies a work record. It confers no authorization. Each action can bind an agent identity, an initiating person or service identity, an approval identity, and an audience. They need to be recorded independently. Where an operation acts as a user, its scope is bounded by that user's current access and the service's permission to act for them. An overnight timer must re-check its authority on execution. A schedule should not perpetuate someone else's revoked permission. [LangChain on company harnesses](https://www.langchain.com/blog/components-building-company-harness).

A second client can reconnect to the same graph state while seeing fewer tools or less context. A shared channel is a concrete case. An incoming message in the same thread can come from a different principal, and the audience is larger. Avoid replaying a private tool output into a shared surface as readily as you avoid calling the tool from there. Retrieval, model context, effect execution, and delivery each need scope checks. [Building Persistent Agents](https://www.langchain.com/blog/building-persistent-agents).

The approval lab checks the proposal ID and a local reviewer role before resuming, then checks them again in the workflow. The supported case is a single local operator simulating actors. In a deployed team system, the surface must authenticate the reviewer and bind their approval to the reviewed payload revision, action, and delivery target. Edits need a new revision. Good interface design gives the approver enough evidence to see why this decision has arrived and what it authorizes.

## What to inspect after three days

A trace should let an operator reconstruct the work item, trigger, effective actor, source versions, decision and effect attempts, timing, feedback, and eventual business outcome. Record the reason when a queue entry is held or a clock advances a task to a quiet terminal state. These cases disappear in a completion-only dashboard. Evaluation can then combine three levels:

- **Invariants** use code checks for duplicate effects, unauthorized decisions, missed required evidence, and schedule bounds.
- **Task quality** uses evidence-grounded review for claim accuracy, recommendation fit, and the usefulness of a question asked instead of an action.
- **Long-run outcomes** need denominators and matched baselines. For an agent facing repeated cases, record missed work, edits per reviewed draft, reviewer time, queues that never clear, and eventual utilization. A change can help one metric while harming another.

A stop operation should set a durable control checked by ingress, new wakes, and effect execution. Cancelling one task leaves other queued work or timers free to run. The labs bound local actions with a finite behavior, and use synthetic stores which can be inspected without enabling an external service. [Building Persistent Agents](https://www.langchain.com/blog/building-persistent-agents).
