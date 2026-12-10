# Run the experiments

Run from the repository root. Use a new temporary directory per run so earlier cases and approvals cannot affect these results.

## 1. Can feedback change the next run?

The release desk drafts a note whenever the evidence is sufficient. The baseline policy accepts a lead. Alice says she only wants drafts with verified evidence. Bob has made no such request. Each command starts a fresh process and reads the same SQLite file.

```sh
goal_db="$(mktemp -d)/goal.sqlite"
goal() { python3 examples/goal_agent.py --db "$goal_db" "$@"; }

goal set-case first --owner alice --evidence lead
goal enqueue baseline --case first --due 0
goal tick --now 0

goal propose verified-only --from-event baseline --by alice
goal review verified-only approve --by reviewer

goal set-case treated --owner alice --evidence lead
goal enqueue treated --case treated --due 0
goal tick --now 0

goal set-case ablation --owner alice --evidence lead
goal enqueue ablation --case ablation --due 0
goal tick --now 0 --ignore-memory

goal set-case control --owner bob --evidence lead
goal enqueue control --case control --due 0
goal tick --now 0

goal tick --now 9
goal set-case treated --owner alice --evidence verified
goal tick --now 10
goal show | python3 -m json.tool
```

Alice's first case drafts. The reviewed lesson makes the matched `treated` case schedule a follow-up, while `ablation` drafts with the lesson explicitly excluded. Bob's case also drafts. Time 9 is idle. At time 10 the follow-up reads the changed case and drafts from verified evidence. Updating the case's evidence does not enqueue an event. The follow-up was already in the inbox.

`show` exposes the source event, feedback owner, review decision, evidence read, selected review ID, clock time, and resulting draft. `review verified-only revoke --by reviewer` removes the sole lesson from new decisions for Alice while preserving its review history. Try a fresh case with an unchanged lead to see the difference. An event with absent evidence gets at most one follow-up and produces no draft if evidence is still absent.

### Run a worker on the real clock

Use a fresh database again and start a worker in another terminal. Use the same absolute database path in both shells.

```sh
python3 examples/goal_agent.py --db .runs/live.sqlite watch
```

In the original terminal, submit a case on the real clock by omitting `--due`.

```sh
python3 examples/goal_agent.py --db .runs/live.sqlite set-case live-1 --owner alice --evidence absent
python3 examples/goal_agent.py --db .runs/live.sqlite enqueue live-1 --case live-1
```

The worker prints `scheduled` after intake and `bound-reached` about ten seconds later if the source stays empty. You can stop the worker with Ctrl+C after `scheduled` and restart it after the due time. It reads the queued follow-up from SQLite. The CLI accepts named fixture actors and can inspect the entire lab database. An authenticated deployment would derive actors from verified credentials and enforce their scopes at ingress.

### Substitute a local language model

If [Ollama](https://docs.ollama.com/api/chat) is already running at `127.0.0.1:11434`, pass `--model YOUR_INSTALLED_MODEL` to `tick` or `watch`. The worker sends the synthetic goal, evidence level, and any approved lesson to the model. The model can choose to draft or recheck, and the worker owns scheduling and effects. Absent evidence always takes the recheck path. On an invalid response or connection failure, the command exits and the event remains queued. Compare matched cases with and without memory. Report the model and check the actual decisions before attributing an effect to the lesson.

## 2. Can an approval survive a crash without a duplicate draft?

This lab uses LangGraph to checkpoint the thread and a separate SQLite receiver to record one draft per proposal. Every CLI invocation below is a new process. `show` exposes both sides.

```sh
graph_dir="$(mktemp -d)"
graph() { uv run --locked python examples/approval_graph.py --workdir "$graph_dir" --thread rel-42 "$@"; }

graph start --draft "Verified release note."
graph show
proposal="$(graph show | python3 -c 'import json,sys; print(json.load(sys.stdin)["pending"][0]["proposal"])')"
graph resume --proposal "$proposal" --by reviewer approve --crash-after-write
graph show
graph recover
graph show
```

The crash command deliberately exits with status 86. Run the commands individually if your shell stops on nonzero status. After the crash, `show` should report a pending `record` step, a saved approval, and one receiver row. `recover` completes the pending step with `already-recorded` and the receiver still has one row. Try `reject` on a fresh thread to see a completed decision with an empty receiver. Use a fresh directory if you want the latter observation to include effects from only that thread.

```sh
uv run --locked python examples/verify.py
```

The verification program covers matched memory runs, review authority and revocation, duplicate intake, a bounded follow-up, cross-process approval and rejection, and recovery after the receiver commits.
