# Apply the Agentic Coding Flywheel

Start at the [user brief](brief.md) and the current [whole-system design](design.md). The lead used separate candidate plans, then revised the actual design against independent critiques before building. [Review rounds and dispositions](reviews/rounds.md) records the important changes. The implementation and verification artifacts are kept separate from intentions in the plan.

Jeffrey Emanuel's [complete guide](https://www.agent-flywheel.com/complete-guide) calls the whole-system reasoning pass **plan space**. A coherent Markdown plan makes it possible to see goal, context, runtime, authority, and proof together. Executable dependencies come next in **bead space**, followed by implementation, replay and correction. The project's use of independent Codex sessions preserves reviewer independence under the subscription scope. It does not reproduce the guide's model-family diversity.

## Repeat the workflow on a new change

1. Put the user's unchanged intent, evidence, outcomes and non-negotiables in the brief. Define what people will see and do after the change.
2. Give the same brief to independent agents before they see one another's plans. Keep their recommendations attributable. Compare them against the source and choose the best mechanisms with reasons.
3. Ask agents who wrote none of the candidate to audit the exact design. Give one reviewer the user's workflow and an opposing reviewer the effective ownership or failure case. Fold discoveries back into the design. Repeat fresh reviews when a substantive finding changes the next version.
4. Translate the converged design into Beads with concrete closure evidence, assignee ownership and dependencies. Use `br ready` and `br dep cycles`. If installed, `bv --robot-triage` independently surfaces queued or dependency-critical work. In this repo the work graph is tracked in [.beads/issues.jsonl](../.beads/issues.jsonl).
5. Build and test on non-overlapping files. Independently compare actual behavior with the original goal. Re-open design decisions when a runtime observation contradicts the plan. The lead handles routine dispositions and discloses unresolved scope decisions. A rep's review of synthetic drafts is part of the product behavior under test, separate from the development-review process.

In a checkout that lacks a local Beads database, initialize or import the tracked queue with the installed Beads tool. The toolbox itself runs with Python and the local Codex CLI, independent of Beads.
