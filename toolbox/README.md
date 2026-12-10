# Operate the local desk

The toolbox reads its goal and playbook from Markdown in each initialized workspace. Start with the default `.runs/toolbox` or create another by passing `--workspace .runs/control` before the subcommand. Set `TOOLBOX_WORKSPACE` in the shell if you use that same alternative for several commands. Each workspace has its own actors, source revisions, proposals, pending jobs and lessons. Keep its tokens and SQLite data local.

## Walk one lead through the job

1. Follow the [start instructions](../README.md) and submit Marsh Observatory as Alice. Bob's token cannot access this account. Open the result as Alice. The worker sees two clear safety checks and a specific topic from a prior meeting.
2. Choose **Record edited draft** in the browser review form. Change the draft and enter a specific writing lesson, such as “End with the exact sentence: Would a short note be useful?” Select **Record decision** to save the edit and lesson together, linked to the original proposal. Inspect the same work ID with `python3 -m toolbox show WORK_ID` and view Alice's lessons with `python3 -m toolbox lessons`.
3. Submit Reed Library with a new event ID. Its contact history starts unknown, and the account fixture expects a source update. Codex can hold it or ask for a recheck and propose a delay. The worker checks the requested delay before saving a wake. The `waiting` result displays its due time. To slow this demonstration, use `--recheck-seconds 45` to set a larger delay window. Stop the worker after it records the wake, while leaving the review desk running.
4. Update the fictional source while the worker is stopped. This operation only adds a record revision. The saved timer is still the only wake source for this work.

   ```sh
   python3 -m toolbox set-check "Reed Library" contact_history clear --detail "No recent teammate contact."
   ```

5. Restart the worker. At or after the saved time it reads the updated packet and Alice's lesson. It drafts once. If the history is still unknown, that work item goes to `held`. Requesting a fresh check after a terminal hold takes a new inbound event.
6. Review the result or revoke the lesson. Other proposals prepared under the superseded context display as stale. To get a current draft, submit the account again with a distinct event ID. The earlier evidence and draft remain inspectable.

A stable event ID is for a retry of the same delivery. Repeating it returns the original work item. A new task for the same account needs a distinct ID. An account owner can change synthetic check status for the demo. In a real system the corresponding data would come from an authorized system of record.

## What each program owns

| Program or files | Job |
|---|---|
| `context/goal.md`, `context/playbook.md` in the initialized workspace | Define the responsibility and write/recheck guidance. Review these files as you would any team instructions. A run captures their actual bytes. |
| SQLite | Persists source revisions, events, queued work, actor-token hashes, proposals, reviews, and lessons. Audit entries capture each run's selected evidence and context digest. |
| `python3 -m toolbox worker` | Claims a due item, evaluates contact and support checks, calls Codex for one bounded action, and commits a validated result only while the scoped input is current. |
| `python3 -m toolbox serve` | Serves a browser desk on localhost. Authenticated actors get their own views. Team visibility is limited to stage and opaque work ID. |
| `python3 -m toolbox status` | Shows whether a worker holds the workspace lock, counts, the next due work and any terminal render failure visible to the actor. |
| `python3 -m toolbox worker --once --reference` | Processes one due item without a model. This mode is intended for workspace and browser tests. |

On the subscription path, the worker confirms ChatGPT login and excludes API key settings before it launches the CLI. A bad credential, rate limit, or invalid model result leaves a recorded failure reason. The worker tries at most twice per stage. After correcting the cause, submit a fresh event for a terminal failure. A stopped or sleeping host delays queued work until the process is available again. SQLite state stays on this machine.

The permanent workspace holds authoritative context and history. Codex receives a scoped packet in an ephemeral run directory and returns a structured candidate. The worker validates the action, evidence IDs and current packet fingerprint. The rep reviews meaning and relevance. Public fixture results illustrate the mechanism. Real outreach, connector identities, retention permissions, and service continuity are separate operating decisions.
