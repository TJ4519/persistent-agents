"""Persistent GTM toolbox. Use your local ChatGPT login for Codex inference."""

import argparse
import json
import os
from pathlib import Path
import sqlite3

from . import worker
from .state import SOURCE_VALUES, Store, StoreError


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--workspace", type=Path,
        default=Path(os.environ.get("TOOLBOX_WORKSPACE", ".runs/toolbox")),
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("init", help="Create a workspace and print local actor tokens once")
    command = commands.add_parser("worker", help="Stay available and process due work")
    command.add_argument("--once", action="store_true")
    command.add_argument("--reference", action="store_true", help="Use the deterministic test renderer")
    command.add_argument("--recheck-seconds", type=int, default=15, help="Maximum suggested recheck delay")
    command = commands.add_parser("serve", help="Serve the local review surface")
    command.add_argument("--port", type=int, default=8765)
    command = commands.add_parser("submit")
    command.add_argument("account")
    command.add_argument("--event", required=True)
    commands.add_parser("inbox")
    commands.add_parser("status")
    commands.add_parser("lessons")
    command = commands.add_parser("show")
    command.add_argument("work_id")
    command = commands.add_parser("review")
    command.add_argument("work_id")
    command.add_argument("--proposal", required=True)
    command.add_argument("decision", choices=("approve", "reject", "edit"))
    command.add_argument("--edited", default="")
    command.add_argument("--lesson", default="")
    command = commands.add_parser("revoke")
    command.add_argument("lesson_id", type=int)
    command = commands.add_parser("set-check", help="Update a synthetic source without creating a trigger")
    command.add_argument("account")
    command.add_argument("kind", choices=SOURCE_VALUES)
    command.add_argument("status")
    command.add_argument("--detail", required=True)
    args = parser.parse_args()
    store = Store(args.workspace)

    try:
        if args.command == "init":
            result = store.initialize()
        elif args.command == "serve":
            from .web import serve
            serve(store, args.port)
            return
        elif args.command == "worker":
            if not 1 <= args.recheck_seconds <= 60:
                raise StoreError("Recheck delay must be between 1 and 60 seconds for this workspace.")
            renderer = worker.reference if args.reference else worker.render
            worker.run(store, once=args.once, renderer=renderer, recheck_seconds=args.recheck_seconds)
            return
        else:
            actor = store.identity(os.environ.get("TOOLBOX_TOKEN"))
            if args.command == "submit":
                result = store.submit(actor, args.event, args.account, "cli")
            elif args.command == "inbox":
                result = store.list_work(actor)
            elif args.command == "show":
                result = store.inspect(actor, args.work_id)
            elif args.command == "status":
                result = store.health(actor)
            elif args.command == "lessons":
                result = store.lessons(actor)
            elif args.command == "review":
                result = store.review(actor, args.work_id, args.proposal, args.decision, args.edited, args.lesson, "cli")
            elif args.command == "revoke":
                result = store.revoke(actor, args.lesson_id, "cli")
            else:
                result = store.update_source(actor, args.account, args.kind, args.status, args.detail, "cli")
        print(json.dumps(result, indent=2), flush=True)
    except KeyboardInterrupt:
        return
    except (StoreError, sqlite3.Error, OSError) as error:
        parser.exit(2, f"{error}\n")


if __name__ == "__main__":
    main()
