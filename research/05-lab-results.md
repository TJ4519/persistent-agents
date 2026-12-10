# What the component labs established

The integrated toolbox is a separate end-to-end experiment. The examples below make individual mechanisms easier to isolate. The source data in all examples is fictional.

## A correction changes a later decision

`uv run --locked python examples/verify.py` ran four tests on 10 December 2026, using independent CLI processes and temporary local databases. The release agent's fixed reference policy produced these outcomes in the matched case:

| Case | Evidence at first decision | Selected lesson | Recorded outcome |
|---|---|---|---|
| Baseline, Alice | Lead | None | Drafted |
| Alice, feedback submitted | Lead | None, review pending | Drafted |
| Alice, feedback approved | Lead | Review 1 | Scheduled |
| Alice, same approved state with memory disabled | Lead | None | Drafted |
| Bob | Lead | None | Drafted |
| Alice, scheduled turn 10 seconds later | Verified | Review 1 | Drafted |
| Alice, feedback revoked | Lead | None | Drafted |

The verification also rejected review by the wrong actor, deduplicated an incoming event, and stopped after one follow-up when evidence remained absent. The matched term is **decision input**, since event IDs differ by design. These results establish an activation, scope, application and revocation path in one reference policy. There is no estimate of general task-quality improvement. [Test and walkthrough](../examples/README.md).

## A worker dies after committing a local effect

A first process reached a pending LangGraph interrupt. A second attempted to approve as the wrong role, then tried a wrong proposal ID. Both left state unchanged. An authorized third process committed the receiver row and exited with status 86 before the graph could finish its record step. On disk, the next step was still `record`, the approved proposal persisted, and the receiver had one row. A fresh process replayed the step and returned `already-recorded`. The graph completed and the effect count stayed at one. A rejected proposal completed with no receiver effect.

The result covers the local receiver's unique proposal key. A remote effect needs comparable reconciliation. [Reusable crash example](../examples/approval_graph.py).

## A matched subscription-backed draft

The standalone GTM packet generator was run twice on Marsh Observatory through `codex-cli 0.144.4`. Local auth reported `Logged in using ChatGPT`. With no injected API key, the two fresh runs read the same fictional CRM, contact history, support, and call records. With the existing fixture lesson, the draft began “Hi Pip,” and closed “Would a two-run comparison help?” Without memory it began “Hello Pip,” and closed “Would you be open to a short follow-up?” Both invoked the specific document extraction topic from the call and cited it for review. Recent outreach at Pebble Archive and a missing contact history at Reed Library triggered a hold in the standalone example before invoking Codex.

This result verifies use of an injected pre-reviewed lesson, using one pair of runs. It is evidence of local runtime compatibility and context application, separate from the full sequence of editing, learning and waking in the toolbox. [Standalone packet example](../examples/gtm/run.py).

## What would move the evidence further

Test with real representative work and observer time, under authorization. Use a sampled holdout containing known source conflicts, silent changes to ownership, noisy edits with no reusable instruction, and authorized users with audience restrictions. Compare per-item correction rate, qualified leads missed, and reviewer labor with the same model and goal. Keep each evaluated outcome attributable to a dated source and explicit review authority.
