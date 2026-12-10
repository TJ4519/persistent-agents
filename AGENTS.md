# Work in this repository

Read [README.md](README.md), [the user brief](plan/brief.md), and [the design and acceptance criteria](plan/design.md) before changing the toolbox. The open-source examples in the research catalog are references. Their local checkouts live under the ignored `upstreams/` directory.

Keep this a workspace-first prototype. Load the relevant versioned goal and playbook, prepare a scoped context packet, and keep action policy and mutable state outside the model. Use the local signed-in Codex CLI for live model behavior and keep test renderers clearly labeled. Use synthetic data and local drafts for reproduction.

Record relevant verification by exact input, runtime, actor, surface and outcome. The tests in `toolbox/verify.py` drive the product surfaces. The smaller mechanism tests in `examples/verify.py` remain independently useful.

Use the [Flywheel plan](plan/README.md) for substantial changes. Give independent reviewers the same brief and exact revision. Reconcile evidence rather than polling the user for routine acceptance. Use existing Beads dependencies for coordination while keeping decisions and source-of-truth paths in the plan. Avoid concurrent edits to the same files. Create a temporary worktree only with the owner's explicit approval of the concurrent-editing need, named owner, and cleanup condition.
