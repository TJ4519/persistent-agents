"""A LangGraph approval that survives process exit and replays a local effect."""

import argparse
from contextlib import closing
import fcntl
import hashlib
import json
import os
from pathlib import Path
import sqlite3
from typing import TypedDict

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt


class Release(TypedDict, total=False):
    proposal: str
    draft: str
    approval: dict[str, str]
    result: str


def wait_for_review(state: Release):
    answer = interrupt({"proposal": state["proposal"], "draft": state["draft"]})
    if answer["by"] != "reviewer" or answer["proposal"] != state["proposal"]:
        raise ValueError("Approval belongs to this proposal and requires the reviewer role.")
    if answer["decision"] not in {"approve", "reject"}:
        raise ValueError("Invalid review decision.")
    return {"approval": answer}


def workflow(checkpointer, receiver: Path, crash_after_write: bool):
    def record_draft(state: Release):
        if state["approval"]["decision"] == "reject":
            return {"result": "rejected"}

        with closing(sqlite3.connect(receiver)) as db, db:
            created = db.execute(
                "INSERT OR IGNORE INTO effects VALUES (?, ?)",
                (state["proposal"], state["draft"]),
            ).rowcount
        if created and crash_after_write:
            print("Draft committed to receiver. Simulating worker crash.", flush=True)
            os._exit(86)
        return {"result": "recorded" if created else "already-recorded"}

    graph = StateGraph(Release)
    graph.add_node("review", wait_for_review)
    graph.add_node("record", record_draft)
    graph.add_edge(START, "review")
    graph.add_edge("review", "record")
    graph.add_edge("record", END)
    return graph.compile(checkpointer=checkpointer)


def describe(graph, config, receiver):
    snapshot = graph.get_state(config)
    pending = [
        item.value for task in snapshot.tasks for item in task.interrupts
    ]
    with closing(sqlite3.connect(receiver)) as db:
        effects = db.execute("SELECT proposal, draft FROM effects ORDER BY proposal").fetchall()
    return {
        "state": snapshot.values,
        "next": snapshot.next,
        "pending": pending,
        "effects": [{"proposal": proposal, "draft": draft} for proposal, draft in effects],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workdir", type=Path, default=Path(".runs/approval"))
    parser.add_argument("--thread", required=True)
    commands = parser.add_subparsers(dest="command", required=True)
    command = commands.add_parser("start")
    command.add_argument("--draft", required=True)
    command = commands.add_parser("resume")
    command.add_argument("--proposal", required=True)
    command.add_argument("--by", required=True)
    command.add_argument("decision", choices=("approve", "reject"))
    command.add_argument("--crash-after-write", action="store_true")
    commands.add_parser("recover")
    commands.add_parser("show")
    args = parser.parse_args()
    args.workdir.mkdir(parents=True, exist_ok=True)
    receiver = args.workdir / "receiver.sqlite"
    config = {"configurable": {"thread_id": args.thread}}

    # Local processes share this workdir. The OS releases the lock on worker death.
    try:
        with (args.workdir / "worker.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            with closing(sqlite3.connect(receiver)) as db, db:
                db.execute("CREATE TABLE IF NOT EXISTS effects (proposal TEXT PRIMARY KEY, draft TEXT NOT NULL)")
            with SqliteSaver.from_conn_string(str(args.workdir / "checkpoints.sqlite")) as saver:
                graph = workflow(saver, receiver, getattr(args, "crash_after_write", False))
                current = describe(graph, config, receiver)
                if args.command == "start":
                    if current["state"] or current["next"]:
                        raise ValueError("Thread already exists. Use show, resume, or recover.")
                    proposal = hashlib.sha256(json.dumps([args.thread, args.draft]).encode()).hexdigest()
                    graph.invoke({"proposal": proposal, "draft": args.draft}, config, durability="sync")
                elif args.command == "resume":
                    if not current["pending"] or args.proposal != current["pending"][0]["proposal"]:
                        raise ValueError("Supply the proposal ID from this thread's pending review.")
                    if args.by != "reviewer":
                        raise ValueError("This decision requires the lab's reviewer role.")
                    decision = {"proposal": args.proposal, "by": args.by, "decision": args.decision}
                    graph.invoke(Command(resume=decision), config, durability="sync")
                elif args.command == "recover":
                    if current["pending"] or current["next"] != ("record",):
                        raise ValueError("There is no interrupted record step to recover.")
                    graph.invoke(None, config, durability="sync")
                print(json.dumps(describe(graph, config, receiver), sort_keys=True))
    except (ValueError, sqlite3.Error) as error:
        parser.exit(2, f"{error}\n")


if __name__ == "__main__":
    main()
