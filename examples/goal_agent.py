"""A local release-monitor agent with a durable inbox and reviewed feedback."""

import argparse
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import time
from urllib.request import Request, build_opener, ProxyHandler

GOAL = "Draft release notes for tracked cases when their evidence is ready."
RECHECK_DELAY = 10
RULE = "Require verified evidence before drafting for this owner."
SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS cases (
    id TEXT PRIMARY KEY,
    owner TEXT NOT NULL,
    evidence TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS events (
    id TEXT PRIMARY KEY,
    case_id TEXT NOT NULL REFERENCES cases(id),
    due INTEGER NOT NULL,
    parent TEXT REFERENCES events(id),
    outcome TEXT,
    read_evidence TEXT,
    read_review INTEGER,
    policy TEXT,
    processed_at INTEGER
);
CREATE TABLE IF NOT EXISTS drafts (
    case_id TEXT PRIMARY KEY REFERENCES cases(id),
    event_id TEXT NOT NULL REFERENCES events(id),
    evidence TEXT NOT NULL,
    body TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS feedback (
    id TEXT PRIMARY KEY,
    source_event TEXT NOT NULL REFERENCES events(id),
    owner TEXT NOT NULL,
    lesson TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS reviews (
    id INTEGER PRIMARY KEY,
    feedback_id TEXT NOT NULL REFERENCES feedback(id),
    reviewer TEXT NOT NULL,
    decision TEXT NOT NULL
);
"""


def set_case(db, args):
    result = db.execute(
        """INSERT INTO cases VALUES (?, ?, ?)
           ON CONFLICT(id) DO UPDATE SET evidence = excluded.evidence
           WHERE cases.owner = excluded.owner""",
        (args.case, args.owner, args.evidence),
    )
    if result.rowcount != 1:
        raise ValueError("A case's owner is fixed at intake.")
    return {"case": args.case, "evidence": args.evidence}


def enqueue(db, args):
    if ":" in args.event:
        raise ValueError("Event IDs may not contain a colon.")
    with db:
        db.execute("BEGIN IMMEDIATE")
        existing = db.execute(
            "SELECT case_id, due FROM events WHERE id = ?", (args.event,)
        ).fetchone()
        if existing:
            if existing["case_id"] != args.case or (
                args.due is not None and existing["due"] != args.due
            ):
                raise ValueError("This event ID already has a different payload.")
            return {"event": args.event, "due": existing["due"], "duplicate": True}
        due = args.due if args.due is not None else int(time.time())
        db.execute(
            "INSERT INTO events (id, case_id, due) VALUES (?, ?, ?)",
            (args.event, args.case, due),
        )
    return {"event": args.event, "due": due, "duplicate": False}


def propose(db, args):
    event = db.execute(
        """SELECT cases.owner FROM events JOIN cases ON cases.id = events.case_id
           WHERE events.id = ? AND events.outcome = 'drafted'""",
        (args.source_event,),
    ).fetchone()
    if event is None:
        raise ValueError("Feedback must cite an event that produced a draft.")
    if args.by != event["owner"]:
        raise ValueError("Only the case owner can submit this feedback.")
    db.execute(
        "INSERT INTO feedback VALUES (?, ?, ?, ?)",
        (args.feedback, args.source_event, args.by, RULE),
    )
    return {"feedback": args.feedback, "status": "proposed"}


def review(db, args):
    if args.by != "reviewer":
        raise ValueError("This decision requires the lab's reviewer role.")
    row = db.execute(
        "INSERT INTO reviews (feedback_id, reviewer, decision) VALUES (?, ?, ?)",
        (args.feedback, args.by, args.decision),
    )
    return {"review": row.lastrowid, "decision": args.decision}


def next_event(db, now, ignore_memory):
    return db.execute(
        """SELECT events.id, case_id, events.due, parent, cases.owner, evidence,
                  EXISTS (SELECT 1 FROM drafts WHERE drafts.case_id = cases.id) AS drafted,
                  CASE WHEN ? THEN NULL ELSE (
                      SELECT CASE WHEN reviews.decision = 'approve' THEN reviews.id END
                      FROM reviews JOIN feedback ON reviews.feedback_id = feedback.id
                      WHERE feedback.owner = cases.owner ORDER BY reviews.id DESC LIMIT 1
                  ) END AS review_id
           FROM events JOIN cases ON cases.id = events.case_id
           WHERE events.outcome IS NULL AND due <= ?
           ORDER BY due, events.id LIMIT 1""",
        (ignore_memory, now),
    ).fetchone()


def choose_action(event, model):
    if event["evidence"] == "absent":
        return "recheck", "evidence guard"
    if not model:
        ready = event["evidence"] == "verified" or event["review_id"] is None
        return ("draft" if ready else "recheck"), "reference"
    context = {"goal": GOAL, "evidence": event["evidence"]}
    if event["review_id"] is not None:
        context["reviewed_lesson"] = RULE
    request = Request(
        "http://127.0.0.1:11434/api/chat",
        headers={"Content-Type": "application/json"},
        data=json.dumps({
            "model": model,
            "stream": False,
            "options": {"temperature": 0},
            "format": {
                "type": "object",
                "properties": {"action": {"enum": ["draft", "recheck"]}},
                "required": ["action"],
            },
            "messages": [
                {"role": "system", "content": "Choose draft or recheck for this synthetic release case. Follow any reviewed lesson."},
                {"role": "user", "content": json.dumps(context)},
            ],
        }).encode(),
    )
    with build_opener(ProxyHandler({})).open(request, timeout=30) as response:
        action = json.loads(json.load(response)["message"]["content"])["action"]
    if action not in ("draft", "recheck"):
        raise ValueError("The model must return draft or recheck.")
    return action, f"ollama:{model}"


def tick(db, now, model, ignore_memory):
    event = next_event(db, now, ignore_memory)
    if event is None:
        return {"status": "idle"}

    if event["drafted"]:
        action, policy = "skip", "existing draft"
    else:
        action, policy = choose_action(event, model)

    with db:
        db.execute("BEGIN IMMEDIATE")
        if event != next_event(db, now, ignore_memory):
            return {"status": "changed", "event": event["id"]}
        outcome = "already-drafted"
        if action == "draft":
            db.execute(
                "INSERT INTO drafts VALUES (?, ?, ?, ?)",
                (
                    event["case_id"], event["id"], event["evidence"],
                    f"Release note draft for {event['case_id']} ({event['evidence']} evidence).",
                ),
            )
            outcome = "drafted"
        elif action == "recheck":
            outcome = "bound-reached"
            if event["parent"] is None:
                db.execute(
                    "INSERT INTO events (id, case_id, due, parent) VALUES (?, ?, ?, ?)",
                    (f"followup:{event['id']}", event["case_id"], now + RECHECK_DELAY, event["id"]),
                )
                outcome = "scheduled"
        db.execute(
            """UPDATE events SET outcome = ?, read_evidence = ?, read_review = ?,
               policy = ?, processed_at = ? WHERE id = ?""",
            (outcome, event["evidence"], event["review_id"], policy, now, event["id"]),
        )
    return {
        "event": event["id"], "case": event["case_id"], "owner": event["owner"],
        "evidence": event["evidence"], "review": event["review_id"],
        "outcome": outcome, "policy": policy,
    }


def emit(value):
    print(json.dumps(value, sort_keys=True), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=Path(".runs/goal.sqlite"))
    commands = parser.add_subparsers(dest="command", required=True)
    command = commands.add_parser("set-case")
    command.add_argument("case")
    command.add_argument("--owner", required=True)
    command.add_argument("--evidence", choices=("absent", "lead", "verified"), required=True)
    command = commands.add_parser("enqueue")
    command.add_argument("event")
    command.add_argument("--case", required=True)
    command.add_argument("--due", type=int)
    command = commands.add_parser("propose")
    command.add_argument("feedback")
    command.add_argument("--from-event", dest="source_event", required=True)
    command.add_argument("--by", required=True)
    command = commands.add_parser("review")
    command.add_argument("feedback")
    command.add_argument("decision", choices=("approve", "revoke"))
    command.add_argument("--by", required=True)
    for name in ("tick", "watch"):
        command = commands.add_parser(name)
        command.add_argument("--model", help="An installed local Ollama model")
        command.add_argument("--ignore-memory", action="store_true", help="Run the memory ablation")
        if name == "tick":
            command.add_argument("--now", type=int)
    commands.add_parser("show")
    args = parser.parse_args()
    args.db.parent.mkdir(parents=True, exist_ok=True)

    try:
        with closing(sqlite3.connect(args.db, isolation_level=None)) as db:
            db.row_factory = sqlite3.Row
            db.executescript(SCHEMA)
            handlers = {"set-case": set_case, "enqueue": enqueue, "propose": propose, "review": review}
            if args.command in handlers:
                emit(handlers[args.command](db, args))
            elif args.command == "show":
                emit({
                    table: [dict(row) for row in db.execute(f"SELECT * FROM {table} ORDER BY rowid")]
                    for table in ("cases", "events", "drafts", "feedback", "reviews")
                })
            elif args.command == "tick":
                now = int(time.time()) if args.now is None else args.now
                emit(tick(db, now, args.model, args.ignore_memory))
            else:
                while True:
                    result = tick(db, int(time.time()), args.model, args.ignore_memory)
                    if result.get("status") == "idle":
                        time.sleep(1)
                    else:
                        emit(result)
    except KeyboardInterrupt:
        return
    except (ValueError, KeyError, OSError, sqlite3.Error) as error:
        parser.exit(2, f"{error}\n")


if __name__ == "__main__":
    main()
