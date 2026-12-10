# Persistent Agents Lab

A local, workspace-first GTM agent using the Codex CLI signed in with ChatGPT. The desk checks a lead against account history, asks Codex for a draft or a follow-up check, and carries the rep's reviewed advice into later work. The CLI and browser share one durable inbox, with separate access for two reps and a team observer.

The implementation is a synthetic counterpart to [LangChain's internal GTM Agent](research/06-langchain-gtm.md), starting from the four tenets in its [Building Persistent Agents](https://www.langchain.com/blog/building-persistent-agents) white paper. Use it to see how standing responsibilities, wakes, reviewed learning, and multiple people and clients work together.

## Run the desk

Use Python 3.11 or newer on macOS or Linux. For live drafts, install the Codex CLI and confirm that `codex login status` reports a ChatGPT sign-in. The worker uses your existing subscription and its usage limits. Start in the repository root.

```sh
python3 -m toolbox init
```

Save the printed Alice, Bob and team tokens locally. Each token belongs to this workspace. Start the worker and the review desk in separate terminals.

```sh
# Worker terminal
python3 -m toolbox worker

# Browser terminal
python3 -m toolbox serve
```

Open [the local review desk](http://127.0.0.1:8765) and use Alice's token. In a terminal with `TOOLBOX_TOKEN` set to Alice's token, submit a fictional lead.

```sh
python3 -m toolbox submit "Marsh Observatory" --event incoming-1
python3 -m toolbox inbox
python3 -m toolbox status
```

Open the work item in the browser and inspect its evidence, draft and trace. Edit the draft and enter a lesson for Alice's later runs. The team token shows the same work's stage, with the rep's details and review controls omitted. The [toolbox walkthrough](toolbox/README.md) follows a work item into a scheduled check, through a worker restart, and into a new Codex session.

Stop the worker and review server with Ctrl+C in their respective terminals. Pending state stays in the workspace directory and work resumes when the worker returns. Local wakes depend on an awake host with a running worker. This prototype records local drafts and reviews.

## Reproduce the evidence

```sh
python3 -m toolbox.verify
python3 -m toolbox.verify --live --report .runs/live-proof.json
uv run --no-project --isolated --with playwright python -m toolbox.verify_browser
uv run --locked python examples/verify.py
```

The first test uses a deterministic renderer to exercise scope, replay, reviewed feedback, and retries. The second also runs fresh subscribed Codex turns, including the request for a future wake and a comparison with memory removed. The optional Playwright test uses an installed Google Chrome browser to exercise the actual review form. The final command checks the release-desk examples, including a LangGraph worker crash after a receiver commits.

- [Research notebook](research/README.md) — White paper, source notes, GTM reconstruction, portability, and observed results.
- [Flywheel and implementation plan](plan/README.md) — Original brief, plan-space reviews, design and dependency queue.
- [Open-source examples at pinned commits](research/04-upstream-examples.md) — LangChain's managed template and ambient workshop, OpenClaw, Letta, and Temporal.
- [Component lab walkthrough](examples/README.md) — Isolate feedback or replay behavior without the integrated desk.

The code and documentation in this repo use the MIT license. Optional upstream checkouts keep their original licenses. Runtime state lives in `.runs/` by default.

[Browse or fork the workspace on GitHub](https://github.com/TJ4519/persistent-agents).
