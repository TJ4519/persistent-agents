"""Fetch license-checked upstream examples at the research revisions."""

import argparse
from pathlib import Path
import subprocess

SOURCES = {
    "managed-template": (
        "https://github.com/langchain-samples/Persistent-Agent.git",
        "3290f69975d09e5cf519f5341ef8748d61036ee0",
    ),
    "ambient-email": (
        "https://github.com/langchain-ai/agents-from-scratch.git",
        "603fc7a4ac6119004f43894395e504a1fefcc6c0",
    ),
    "openclaw": (
        "https://github.com/openclaw/openclaw.git",
        "f7024d4859015ccf6d47e7d1bae1644e84fab565",
    ),
    "letta": (
        "https://github.com/letta-ai/letta.git",
        "8816d3a8516893bfdc0fa14bfb1235226012e295",
    ),
    "temporal-python": (
        "https://github.com/temporalio/samples-python.git",
        "c687cd265289b17f78f7cfe65926b2785a9a3064",
    ),
}


def git(*args, cwd=None, capture=False):
    return subprocess.run(
        ["git", *args], cwd=cwd, check=True, text=True, capture_output=capture,
    ).stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", choices=SOURCES)
    parser.add_argument("--directory", type=Path, default=Path("upstreams"))
    args = parser.parse_args()
    remote, revision = SOURCES[args.source]
    target = args.directory / args.source
    try:
        if target.exists():
            local_root = git("rev-parse", "--show-toplevel", cwd=target, capture=True)
            if Path(local_root.strip()).resolve() != target.resolve():
                parser.error(f"{target} exists and is not a standalone checkout.")
            origin = git("remote", "get-url", "origin", cwd=target, capture=True).strip()
            head = git("rev-parse", "HEAD", cwd=target, capture=True).strip()
            if origin != remote or head != revision:
                parser.error(f"{target} exists at a different origin or revision.")
        else:
            args.directory.mkdir(parents=True, exist_ok=True)
            target.mkdir()
            git("init", "--quiet", cwd=target)
            git("remote", "add", "origin", remote, cwd=target)
            git("fetch", "--quiet", "--depth=1", "origin", revision, cwd=target)
            git("checkout", "--quiet", "--detach", "FETCH_HEAD", cwd=target)
        print(f"{target} at {revision}")
    except subprocess.CalledProcessError as error:
        parser.exit(error.returncode, f"Git could not prepare {target}. Use --directory to retry in a fresh location.\n")


if __name__ == "__main__":
    main()
