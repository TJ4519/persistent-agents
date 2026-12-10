# One persistent-agent journey with signed-in Codex

On 10 December 2026 the test opened a fresh local workspace, checked the account owner at intake, and used Codex CLI 0.144.4 authenticated with ChatGPT. Model calls ran in fresh CLI sessions. The same SQLite work records were available on command line and the loopback review desk.

## What happened

1. Alice's Marsh Observatory lead arrived. A retry returned the same work ID. Codex grounded a draft in the CRM and the customer's earlier question about comparing document extraction runs. Alice's simulated review saved a real edit and a scoped lesson linked to the immutable proposal.
2. A separate Reed Library lead arrived. The evidence showed an imminent source sync but the contact history was unknown. In the live CLI/HTTP trial, Codex chose a six-second recheck within a four-to-eight-second window. The worker saved it and was killed. A synthetic source update then recorded clear contact history without enqueuing another job.
3. A replacement worker reached the saved wake on the real clock. It reloaded current history and Alice's approved lesson. The result ended “Would a short note be useful?” A fresh Codex run on that same packet with memory removed ended “Would you be open to a short follow-up?” The baseline and improved drafts were fictional. The outcome establishes adherence to one cited correction.
4. The team observer could see the work ID and stage. Bob could neither read Alice's work by ID nor approve it. Revoking Alice's lesson excluded it from later packets and made the waiting review's proposal stale. The previous committed edit could still be safely retried.

## Boundary controls

| Question | Observation |
|---|---|
| Does the goal span multiple work items? | The same local goal and playbook governed Marsh and Reed. Work continued after the first rep decision. Pebble Archive was held for recent teammate contact. |
| Can it continue while run processes are replaced? | The scheduled release survived a killed worker. A separate process-death test killed a worker just after claim and observed a second attempt with one final proposal. |
| Does the worker enforce limits on model decisions? | A proposed nine-second delay under an eight-second limit was rejected. A model-shaped hold produced no timer. When the permitted recheck still lacked evidence, the runtime held the case without a second inference. |
| Do guidance and records affect the real decision? | A changed playbook invalidated a draft in flight. The second successful attempt sealed a new digest while the first packet stayed visible. Missing or malformed guidance took a bounded error path. |
| Is authorization visible in two clients? | A real Chrome session at 390 pixels loaded the CLI-created work ID and proposal, saved an edit, and showed a redacted view for the team token. The CLI read back the authenticated browser decision. |
| Does a second workspace have its own authority and memory? | Tokens and work IDs from the first workspace failed against the second workspace. |

```sh
python3 -m toolbox.verify
python3 -m toolbox.verify --live --report .runs/live-proof.json
uv run --no-project --isolated --with playwright python -m toolbox.verify_browser --live --report .runs/chrome-live-proof.json
```

The first command uses an explicit reference renderer. The second uses live Codex and a scripted HTTP client. The third uses live Codex and enters the edit into the actual Chrome form before the later wake. Local proof reports contain only synthetic case data and operational receipts. Subscription limits and host availability still govern live execution. A production version would need separate qualification for actual data, uptime, delivery authority and performance across a representative workload.

The combined Chrome and Codex run passed. Chrome saved the first rep edit on the same work and proposal that the CLI showed. Codex selected six seconds, the stored timer survived a killed worker, and the resumed and memory-free drafts used the two different closings quoted above. The independent browser-only pass used the reference renderer.

From a fresh public Git clone of `2e34a0a7bcba3d0644a71ed0b4fe4596ce80df8e`, the reference suite and all four component checks passed against the archived source. That release contains the same product and test code as this closeout. [Public source revision](https://github.com/TJ4519/persistent-agents/tree/2e34a0a7bcba3d0644a71ed0b4fe4596ce80df8e).
