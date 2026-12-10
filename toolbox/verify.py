"""Drive the integrated toolbox through its real clients and worker."""

import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import select
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from . import worker

CORRECTION = "End with the exact sentence: Would a short note be useful?"
CLOSING = "Would a short note be useful?"


@contextmanager
def process(command):
    child = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        yield child
    finally:
        if child.poll() is None:
            child.terminate()
        try:
            child.wait(timeout=4)
        except subprocess.TimeoutExpired:
            child.kill()
            child.wait(timeout=4)
        child.stdout.close()
        child.stderr.close()


def first_output(child):
    if not select.select([child.stdout], [], [], 8)[0]:
        raise AssertionError("Expected a readiness line from the process.")
    line = child.stdout.readline()
    if not line:
        raise AssertionError(child.stderr.read())
    return json.loads(line)


class Workspace:
    def __init__(self, path):
        self.path = path
        self.command = [sys.executable, "-m", "toolbox", "--workspace", str(path)]
        self.tokens = self.cli("init")["tokens"]

    def cli(self, *args, actor=None, status=0):
        env = dict(os.environ, TOOLBOX_TOKEN=self.tokens[actor]) if actor else os.environ
        result = subprocess.run(
            [*self.command, *args], env=env, text=True, capture_output=True, timeout=220,
        )
        assert result.returncode == status, (args, result.stdout, result.stderr, status)
        return json.loads(result.stdout) if status == 0 else result.stderr

    def queue(self, event, account="Marsh Observatory", actor="alice"):
        return self.cli("submit", account, "--event", event, actor=actor)["id"]

    def show(self, job):
        return self.cli("show", job, actor="alice")

    def wait_for(self, job, state, timeout=200):
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            item = self.show(job)
            if item["state"] == state:
                return item
            if item["state"] in ("failed", "held"):
                raise AssertionError(item)
            time.sleep(0.3)
        raise AssertionError(f"{job} did not reach {state}")


def request(url, token=None, data=None, status=200):
    headers = {"Authorization": "Bearer " + token} if token else {}
    if data is not None:
        headers["Content-Type"] = "application/json"
    call = Request(url, headers=headers, data=json.dumps(data).encode() if data is not None else None)
    try:
        with urlopen(call, timeout=6) as response:
            assert response.status == status, response.status
            return json.loads(response.read())
    except HTTPError as error:
        body = error.read().decode()
        assert error.code == status, (error.code, body)
        return json.loads(body)


def claimed(item):
    return [entry["data"] for entry in item["trace"] if entry["kind"] == "claimed"]


def integrated(workspace, live, browser_review=None):
    model = [] if live else ["--reference"]
    alice, bob, team = (workspace.tokens[name] for name in ("alice", "bob", "team"))
    first = workspace.queue("inbound-1")
    duplicate = workspace.cli("submit", "Marsh Observatory", "--event", "inbound-1", actor="alice")
    assert duplicate["id"] == first and duplicate["duplicate"], duplicate
    workspace.cli("submit", "Reed Library", "--event", "inbound-1", actor="alice", status=2)

    with process([*workspace.command, "serve", "--port", "0"]) as server:
        url = first_output(server)["url"].rstrip("/")
        assert request(url + f"/api/work/{first}", team) == {"id": first, "state": "queued"}
        request(url + f"/api/work/{first}", bob, status=404)
        workspace.cli("show", first, actor="bob", status=2)
        request(url + "/api/work", bob, {"event": "no", "account": "Marsh Observatory", "actor": "alice"}, status=400)
        request(url + "/api/work", bob, {"event": "no", "account": "Marsh Observatory"}, status=404)
        assert workspace.cli("worker", "--once", *model)["state"] == "ready"
        ready = request(url + f"/api/work/{first}", alice)
        assert ready["proposal"]["id"] == workspace.show(first)["proposal"]["id"]
        assert {"crm-a", "call-a"}.issubset(ready["proposal"]["evidence_ids"])
        assert "document extraction" in ready["proposal"]["body"].lower()
        if live:
            assert CLOSING not in ready["proposal"]["body"]
        edit = {
            "proposal": ready["proposal"]["id"], "decision": "edit",
            "edited": ready["proposal"]["body"] + "\n\n" + CLOSING,
            "lesson": CORRECTION,
        }
        endpoint = url + f"/api/work/{first}/review"
        request(endpoint, team, edit, status=403)
        request(endpoint, bob, edit, status=404)
        request(endpoint, alice, dict(edit, proposal="old-draft"), status=409)
        if browser_review:
            browser_review(url, workspace.tokens, first, edit)
            review = workspace.show(first)["review"]
        else:
            review = request(endpoint, alice, edit)
        assert review["lesson_id"] is not None
        assert request(endpoint, alice, edit) == review
        request(endpoint, alice, dict(edit, edited="Another edit"), status=409)
        assert workspace.show(first)["review"] == review
        assert request(url + "/api/lessons", bob) == []
        assert request(url + f"/api/work/{first}", team) == {"id": first, "state": "reviewed"}

        second = workspace.queue("inbound-2", account="Reed Library")
        watching = [*workspace.command, "worker", "--recheck-seconds", "8", *model]
        with process(watching) as first_worker:
            waiting = workspace.wait_for(second, "waiting")
            assert waiting["origin"] == "agent"
            assert workspace.cli("status", actor="alice")["worker"] == "running"
            first_worker.kill()
        assert workspace.cli("status", actor="alice")["worker"] == "stopped"
        assert workspace.show(second)["state"] == "waiting"
        assert len(claimed(waiting)) == 1
        scheduled = next(entry for entry in waiting["trace"] if entry["kind"] == "scheduled")
        assert 4 <= scheduled["data"]["delay_seconds"] <= 8
        workspace.cli(
            "set-check", "Reed Library", "contact_history", "clear",
            "--detail", "The simulated CRM now confirms no outreach in the last seven days.",
            actor="alice",
        )
        with process(watching):
            completed = workspace.wait_for(second, "ready")
            assert completed["origin"] == "agent"
        assert [row["id"] for row in workspace.cli("inbox", actor="alice")] == [first, second]
        runs = claimed(completed)
        assert [row["packet"]["action_options"] for row in runs] == [["hold", "recheck"], ["draft"]]
        assert runs[1]["packet"]["checks"]["contact_history"] == "clear"
        assert runs[1]["packet"]["reviewed_memory"][0]["id"] == review["lesson_id"]
        assert CLOSING in completed["proposal"]["body"]

        comparison_packet = dict(runs[1]["packet"], reviewed_memory=[])
        render = worker.render if live else worker.reference
        comparison, control_runtime = render(comparison_packet)
        worker.validate(comparison_packet, comparison)
        assert CLOSING not in comparison["body"]
        assert comparison["evidence_ids"] == completed["proposal"]["evidence_ids"] or "crm-c" in comparison["evidence_ids"]

        workspace.cli("revoke", str(review["lesson_id"]), actor="alice")
        stale = request(url + f"/api/work/{second}", alice)
        assert stale["proposal"]["stale"]
        request(
            url + f"/api/work/{second}/review", alice,
            {"proposal": stale["proposal"]["id"], "decision": "approve"}, status=409,
        )
        assert request(endpoint, alice, edit) == review

        freshly_grounded = workspace.queue("inbound-3", account="Reed Library")
        assert workspace.cli("worker", "--once", "--reference")["state"] == "ready"
        assert claimed(workspace.show(freshly_grounded))[0]["packet"]["reviewed_memory"] == []
        blocked = workspace.queue("bob-recent-contact", account="Pebble Archive", actor="bob")
        assert workspace.cli("worker", "--once", "--reference")["state"] == "held"
        bob_case = request(url + f"/api/work/{blocked}", bob)
        assert "proposal" not in bob_case
        assert claimed(bob_case)[0]["packet"]["reviewed_memory"] == []
        assert all(entry["kind"] != "rendered" for entry in bob_case["trace"])

    result = {
        "mode": "signed-in Codex" if live else "deterministic reference",
        "first_draft": ready["proposal"],
        "first_review_surface": next(entry["surface"] for entry in workspace.show(first)["trace"] if entry["kind"] == "review"),
        "review_client": "Chrome" if browser_review else "loopback HTTP test client",
        "lesson": review["lesson_id"],
        "wake_timeline": [
            entry for entry in completed["trace"] if entry["kind"] in ("rendered", "scheduled", "ready")
        ],
        "second_draft": completed["proposal"],
        "comparison_without_memory": comparison,
        "comparison_runtime": control_runtime,
        "same_work_ids_across_clients": [first, second],
        "recheck_count": 1,
        "bounds": ["cross-rep denied", "team sees stage only", "blocked suppressed", "revoked absent", "stale review denied"],
    }
    if live:
        assert all(
            event["data"]["runtime"]["login"] == "ChatGPT"
            for event in result["wake_timeline"] if event["kind"] == "rendered"
        )
    return result


def failure_and_isolation(root):
    left = Workspace(root / "left")
    right = Workspace(root / "right")
    job = left.queue("claim-cut")
    right.cli("show", job, actor="alice", status=2)
    proc = subprocess.run(
        [*right.command, "inbox"], env=dict(os.environ, TOOLBOX_TOKEN=left.tokens["alice"]),
        text=True, capture_output=True, timeout=10,
    )
    assert proc.returncode == 2 and "valid workspace token" in proc.stderr

    blocking = (
        "import time, sys; from pathlib import Path;"
        "from toolbox.state import Store; from toolbox.worker import run;"
        "run(Store(Path(sys.argv[1])),renderer=lambda _: time.sleep(100))"
    )
    with process([sys.executable, "-c", blocking, str(left.path)]) as child:
        left.wait_for(job, "running", timeout=8)
        child.kill()
    assert left.show(job)["state"] == "running"
    with process([*left.command, "worker", "--reference"]):
        assert left.wait_for(job, "ready", timeout=10)["proposal"]
    history = left.show(job)
    assert sum(entry["kind"] == "recovered" for entry in history["trace"]) == 1
    assert [data["attempt"] for data in claimed(history)] == [1, 2]

    # Alter current context during the one time the renderer holds a stale snapshot.
    from .state import Store
    store = Store(left.path)
    old_playbook = claimed(history)[0]["packet"]["playbook"]
    document = left.path / "context" / "playbook.md"
    fresh = left.queue("stale-render")
    def renderer(packet):
        document.write_text(old_playbook + "\nUse concise questions.\n")
        return worker.reference(packet)
    worker.run(store, once=True, renderer=renderer)
    pending = left.show(fresh)
    assert pending["state"] == "queued" and "proposal" not in pending
    assert any(entry["kind"] == "stale-output" for entry in pending["trace"])
    with process([*left.command, "worker", "--reference"]):
        completed = left.wait_for(fresh, "ready", timeout=10)
    assert claimed(completed)[0]["packet"]["playbook"] == old_playbook
    assert claimed(completed)[-1]["packet"]["playbook"].endswith("Use concise questions.\n")
    assert claimed(completed)[0]["digest"] != claimed(completed)[-1]["digest"]
    assert claimed(left.show(job))[0]["packet"]["playbook"] == old_playbook

    fresh = left.queue("failure-budget")
    def failure(_):
        raise RuntimeError("Synthetic renderer failure")
    worker.run(store, once=True, renderer=failure)
    time.sleep(1.05)
    worker.run(store, once=True, renderer=failure)
    assert left.show(fresh)["state"] == "failed"
    assert left.cli("worker", "--once", "--reference")["state"] == "idle"
    assert left.cli("status", actor="alice")["last_error"] == "Synthetic renderer failure"

    unresolved = left.queue("one-recheck", "Reed Library")
    assert left.cli("worker", "--once", "--reference", "--recheck-seconds", "1")["state"] == "waiting"
    time.sleep(1.05)
    assert left.cli("worker", "--once", "--reference")["state"] == "held"
    assert sum(entry["kind"] == "rendered" for entry in left.show(unresolved)["trace"]) == 1

    document.unlink()
    with process([*left.command, "serve", "--port", "0"]) as server:
        url = first_output(server)["url"].rstrip("/")
        item = request(url + f"/api/work/{job}", left.tokens["alice"])
        assert item["proposal"]["stale"] and "UTF-8" in item["reason"]
        request(
            url + f"/api/work/{job}/review", left.tokens["alice"],
            {"proposal": item["proposal"]["id"], "decision": "approve"}, status=409,
        )
    document.write_bytes(b"\xff")
    bad_context = left.queue("invalid-playbook")
    assert left.cli("worker", "--once", "--reference")["state"] == "queued"
    time.sleep(1.05)
    assert left.cli("worker", "--once", "--reference")["state"] == "failed"
    assert [entry["kind"] for entry in left.show(bad_context)["trace"]] == ["intake", "input-error", "input-error"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help="Call Codex through the current ChatGPT login")
    parser.add_argument("--report", type=Path, help="Save a redacted, synthetic reproduction report")
    args = parser.parse_args()
    with TemporaryDirectory(prefix="persistent-proof-") as directory:
        root = Path(directory)
        result = integrated(Workspace(root / "journey"), args.live)
        failure_and_isolation(root)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(result, indent=2) + "\n")
    print("Verified two work surfaces, held and resumed cases, review and revocation, and crash recovery.", flush=True)


if __name__ == "__main__":
    main()
