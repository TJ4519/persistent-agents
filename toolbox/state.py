"""Transactional workflow and authorization for a single local workspace."""

from contextlib import closing, contextmanager
import fcntl
from hashlib import sha256
import json
from pathlib import Path
import secrets
import shutil
import sqlite3
import time

HERE = Path(__file__).resolve().parent
FIXTURE = HERE.parent / "examples" / "gtm" / "fixtures.json"
MAX_ATTEMPTS = 2
CHECKS = ("contact_history", "support")
SOURCE_VALUES = {"contact_history": {"unknown", "recent", "clear"}, "support": {"unknown", "open", "clear"}}
SCHEMA = """
CREATE TABLE IF NOT EXISTS actors (
    name TEXT PRIMARY KEY, token_hash TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS sources (
    rev INTEGER PRIMARY KEY, account TEXT NOT NULL, kind TEXT NOT NULL,
    data TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS sources_current ON sources(account, kind, rev);
CREATE TABLE IF NOT EXISTS work (
    id TEXT PRIMARY KEY, owner TEXT NOT NULL, event TEXT NOT NULL,
    account TEXT NOT NULL, state TEXT NOT NULL, due REAL NOT NULL,
    origin TEXT NOT NULL, reason TEXT, followups INTEGER NOT NULL DEFAULT 0,
    attempts INTEGER NOT NULL DEFAULT 0,
    UNIQUE(owner, event)
);
CREATE TABLE IF NOT EXISTS proposals (
    id TEXT PRIMARY KEY, work_id TEXT NOT NULL UNIQUE REFERENCES work(id),
    result TEXT NOT NULL, digest TEXT NOT NULL, packet TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS reviews (
    proposal TEXT PRIMARY KEY REFERENCES proposals(id), decision TEXT NOT NULL,
    edited TEXT NOT NULL, lesson TEXT NOT NULL, lesson_id INTEGER
);
CREATE TABLE IF NOT EXISTS lessons (
    id INTEGER PRIMARY KEY, owner TEXT NOT NULL, proposal TEXT NOT NULL REFERENCES proposals(id),
    instruction TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS audit (
    seq INTEGER PRIMARY KEY, work_id TEXT REFERENCES work(id), actor TEXT NOT NULL,
    surface TEXT NOT NULL, time REAL NOT NULL, kind TEXT NOT NULL, data TEXT NOT NULL
);
"""


class StoreError(ValueError):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def encoded(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def fingerprint(value):
    return sha256(encoded(value).encode()).hexdigest()


def receipt(db, work_id, actor, surface, kind, data):
    db.execute(
        "INSERT INTO audit (work_id, actor, surface, time, kind, data) VALUES (?, ?, ?, ?, ?, ?)",
        (work_id, actor, surface, time.time(), kind, encoded(data)),
    )


class Store:
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.path = self.root / "state.sqlite"

    @contextmanager
    def connect(self, write=False, initialize=False):
        if not initialize and not self.path.is_file():
            raise StoreError("Initialize this workspace before using it.", 404)
        with closing(sqlite3.connect(self.path, isolation_level=None)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA foreign_keys = ON")
            db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield db

    def initialize(self):
        self.root.mkdir(parents=True, exist_ok=True, mode=0o700)
        instructions = self.root / "context"
        instructions.mkdir(exist_ok=True)
        for name in ("goal.md", "playbook.md"):
            if not (instructions / name).exists():
                shutil.copyfile(HERE / "context" / name, instructions / name)
        self.path.touch(mode=0o600, exist_ok=True)
        with self.connect(initialize=True) as db:
            db.executescript(SCHEMA)
        with self.connect(write=True) as db:
            if db.execute("SELECT 1 FROM actors LIMIT 1").fetchone():
                raise StoreError("Workspace is already initialized. Keep the tokens from its first init.", 409)
            tokens = {actor: secrets.token_urlsafe(32) for actor in ("alice", "bob", "team")}
            db.executemany(
                "INSERT INTO actors VALUES (?, ?)",
                [(actor, fingerprint(token)) for actor, token in tokens.items()],
            )
            records = json.loads(FIXTURE.read_text())["records"]
            db.executemany(
                "INSERT INTO sources(account, kind, data) VALUES (?, ?, ?)",
                [(entry["account"], entry["type"], encoded(entry)) for entry in records],
            )
        return {"workspace": str(self.root), "tokens": tokens}

    def identity(self, token):
        if not token or len(token) > 256:
            raise StoreError("A valid workspace token is required.", 401)
        with self.connect() as db:
            row = db.execute("SELECT name FROM actors WHERE token_hash = ?", (fingerprint(token),)).fetchone()
        if row is None:
            raise StoreError("A valid workspace token is required.", 401)
        return row["name"]

    def sources(self, db, account):
        rows = db.execute(
            """SELECT data, rev FROM sources WHERE rev IN (
                   SELECT MAX(rev) FROM sources WHERE account = ? GROUP BY kind
               ) ORDER BY kind""",
            (account,),
        )
        return [dict(json.loads(row["data"]), revision=row["rev"]) for row in rows]

    def ensure_owner(self, records, actor):
        owner = next((row["owner"] for row in records if row["type"] == "crm"), None)
        if owner != actor:
            raise StoreError("No matching account or work for this actor.", 404)

    def work_row(self, db, actor, work_id):
        row = db.execute("SELECT * FROM work WHERE id = ?", (work_id,)).fetchone()
        if row is None or actor not in (row["owner"], "team"):
            raise StoreError("No matching account or work for this actor.", 404)
        return row

    def submit(self, actor, event, account, surface):
        if actor == "team":
            raise StoreError("The team view is read-only.", 403)
        if not isinstance(event, str) or not event.strip() or len(event) > 120 or not isinstance(account, str):
            raise StoreError("Supply an account and a nonempty event ID up to 120 characters.")
        with self.connect(write=True) as db:
            self.ensure_owner(self.sources(db, account), actor)
            found = db.execute("SELECT * FROM work WHERE owner = ? AND event = ?", (actor, event)).fetchone()
            if found:
                if found["account"] != account:
                    raise StoreError("This event ID already has a different account.", 409)
                return dict(self.summary(found, actor), duplicate=True)
            work_id = secrets.token_hex(12)
            db.execute(
                """INSERT INTO work(id, owner, event, account, state, due, origin)
                   VALUES (?, ?, ?, ?, 'queued', ?, 'ingress')""",
                (work_id, actor, event, account, time.time()),
            )
            receipt(db, work_id, actor, surface, "intake", {"event": event, "account": account})
            return dict(self.summary(self.work_row(db, actor, work_id), actor), duplicate=False)

    def summary(self, row, actor):
        fields = ("id", "state") if actor == "team" else ("id", "state", "account", "event", "origin", "due", "reason")
        return {field: row[field] for field in fields}

    def list_work(self, actor):
        with self.connect() as db:
            rows = db.execute("SELECT * FROM work ORDER BY rowid") if actor == "team" else db.execute(
                "SELECT * FROM work WHERE owner = ? ORDER BY rowid", (actor,)
            )
            return [self.summary(row, actor) for row in rows]

    def packet(self, db, row):
        try:
            goal = (self.root / "context" / "goal.md").read_text(encoding="utf-8")
            playbook = (self.root / "context" / "playbook.md").read_text(encoding="utf-8")
        except (OSError, UnicodeError) as error:
            raise StoreError("The workspace needs readable UTF-8 goal and playbook files.", 409) from error
        evidence = self.sources(db, row["account"])
        self.ensure_owner(evidence, row["owner"])
        status_by_kind = {record["type"]: record.get("status", "unknown") for record in evidence}
        checks = {kind: status_by_kind.get(kind, "unknown") for kind in CHECKS}
        approved = db.execute(
            """SELECT id, instruction, proposal FROM lessons WHERE owner = ? AND active = 1
               ORDER BY id DESC LIMIT 6""",
            (row["owner"],),
        )
        return {
            "goal": goal,
            "playbook": playbook,
            "account": row["account"],
            "owner": row["owner"],
            "checks": checks,
            "evidence": evidence,
            "reviewed_memory": [dict(lesson) for lesson in approved],
            "action_options": ["draft"] if set(checks.values()) == {"clear"} else ["hold", "recheck"],
        }

    def inspect(self, actor, work_id):
        with self.connect() as db:
            row = self.work_row(db, actor, work_id)
            result = self.summary(row, actor)
            if actor == "team":
                return result
            trace = db.execute(
                """SELECT seq, actor, surface, time, kind, data FROM audit
                   WHERE work_id = ? ORDER BY seq""",
                (work_id,),
            )
            result["trace"] = [dict(entry, data=json.loads(entry["data"])) for entry in trace]
            proposal = db.execute("SELECT * FROM proposals WHERE work_id = ?", (work_id,)).fetchone()
            if proposal:
                review = db.execute("SELECT * FROM reviews WHERE proposal = ?", (proposal["id"],)).fetchone()
                stale = False
                if review is None:
                    try:
                        stale = fingerprint(self.packet(db, row)) != proposal["digest"]
                    except StoreError as error:
                        stale = True
                        result["reason"] = str(error)
                result["proposal"] = dict(
                    json.loads(proposal["result"]), id=proposal["id"], stale=stale, digest=proposal["digest"],
                )
                result["review"] = dict(review) if review else None
            return result

    def review(self, actor, work_id, proposal, decision, edited, lesson, surface):
        if actor == "team":
            raise StoreError("The team view is read-only.", 403)
        if not all(isinstance(value, str) for value in (proposal, decision, edited, lesson)):
            raise StoreError("Review fields must be text.")
        if decision not in ("approve", "reject", "edit") or len(edited) > 8000 or len(lesson) > 500:
            raise StoreError("Invalid decision or review length.")
        edited, lesson = edited.strip(), lesson.strip()
        if (decision == "edit" and not edited) or (decision != "edit" and (edited or lesson)):
            raise StoreError("A lesson can accompany a nonempty edit only.")
        with self.connect(write=True) as db:
            row = self.work_row(db, actor, work_id)
            candidate = db.execute(
                "SELECT * FROM proposals WHERE work_id = ? AND id = ?", (work_id, proposal),
            ).fetchone()
            if candidate is None:
                raise StoreError("Supply the proposal ID from this work item.", 409)
            previous = db.execute("SELECT * FROM reviews WHERE proposal = ?", (proposal,)).fetchone()
            if previous:
                if (decision, edited, lesson) != (previous["decision"], previous["edited"], previous["lesson"]):
                    raise StoreError("A different review was already committed.", 409)
                return dict(previous)
            if fingerprint(self.packet(db, row)) != candidate["digest"]:
                raise StoreError("This proposal is stale. Submit a new event to get a current draft.", 409)
            if decision == "edit" and edited == json.loads(candidate["result"])["body"].strip():
                raise StoreError("The edited draft must differ from the original.")
            lesson_id = None
            if lesson:
                lesson_id = db.execute(
                    "INSERT INTO lessons(owner, proposal, instruction) VALUES (?, ?, ?)",
                    (actor, proposal, lesson),
                ).lastrowid
            db.execute("INSERT INTO reviews VALUES (?, ?, ?, ?, ?)", (proposal, decision, edited, lesson, lesson_id))
            db.execute("UPDATE work SET state = 'reviewed' WHERE id = ?", (work_id,))
            receipt(db, work_id, actor, surface, "review", {"decision": decision, "proposal": proposal, "lesson_id": lesson_id})
            return dict(db.execute("SELECT * FROM reviews WHERE proposal = ?", (proposal,)).fetchone())

    def lessons(self, actor):
        with self.connect() as db:
            return [dict(row) for row in db.execute(
                "SELECT id, instruction, proposal, active FROM lessons WHERE owner = ? ORDER BY id", (actor,)
            )]

    def revoke(self, actor, lesson_id, surface):
        if actor == "team":
            raise StoreError("The team view is read-only.", 403)
        with self.connect(write=True) as db:
            found = db.execute(
                """SELECT l.active, p.work_id FROM lessons l JOIN proposals p ON l.proposal = p.id
                   WHERE l.id = ? AND l.owner = ?""",
                (lesson_id, actor),
            ).fetchone()
            if not found:
                raise StoreError("No matching lesson for this actor.", 404)
            if found["active"]:
                db.execute("UPDATE lessons SET active = 0 WHERE id = ?", (lesson_id,))
                receipt(db, found["work_id"], actor, surface, "revoked", {"lesson_id": lesson_id})
            return {"id": lesson_id, "active": False}

    def update_source(self, actor, account, kind, status, detail, surface):
        if actor == "team":
            raise StoreError("The team view is read-only.", 403)
        if kind not in SOURCE_VALUES or status not in SOURCE_VALUES[kind] or len(detail) > 1000:
            raise StoreError("Use a valid fixture check, status, and detail.")
        with self.connect(write=True) as db:
            self.ensure_owner(self.sources(db, account), actor)
            item = {"id": f"{kind}-update-{secrets.token_hex(6)}", "account": account, "type": kind, "status": status, "detail": detail}
            revision = db.execute(
                "INSERT INTO sources(account, kind, data) VALUES (?, ?, ?)", (account, kind, encoded(item)),
            ).lastrowid
            receipt(db, None, actor, surface, "fixture-source", {"account": account, "source": item["id"], "revision": revision})
            return dict(item, revision=revision)

    def health(self, actor):
        running = False
        if (self.root / "worker.lock").exists():
            with (self.root / "worker.lock").open("rb") as lock:
                try:
                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    running = True
        with self.connect() as db:
            all_rows = db.execute("SELECT * FROM work") if actor == "team" else db.execute(
                "SELECT * FROM work WHERE owner = ?", (actor,)
            )
            rows = list(all_rows)
        counts = {}
        for row in rows:
            counts[row["state"]] = counts.get(row["state"], 0) + 1
        due = [row["due"] for row in rows if row["state"] in ("queued", "waiting")]
        errors = [row["reason"] for row in rows if row["state"] == "failed"]
        return {
            "worker": "running" if running else "stopped", "counts": counts,
            "next_due": min(due, default=None), "last_error": errors[-1] if errors and actor != "team" else None,
        }
