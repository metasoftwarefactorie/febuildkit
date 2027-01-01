#!/usr/bin/env python3
"""Build and verify this fork's public entry point index without running product code."""

import argparse
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
INDEX = "architecture/INDEX.md"


def read(path, staged):
    if staged:
        return subprocess.check_output(
            ["git", "show", ":" + path], cwd=ROOT
        ).decode("utf-8")
    return (ROOT / path).read_text(encoding="utf-8")


def render(staged):
    doc = json.loads(read("architecture/repo.json", staged))
    if doc["schema"] != "msf-repo/v1" or doc["links"]:
        raise ValueError("expected a standalone fork descriptor")
    lines = ["# " + doc["id"], "", doc["summary"], "", "## Entry points", ""]
    for path in doc["entrypoints"]:
        if (not re.fullmatch(r"[a-zA-Z0-9_.-]+(?:/[a-zA-Z0-9_.-]+)*", path)
                or any(part in {".", "..", ".git"} for part in path.split("/"))):
            raise ValueError("unsafe entry point")
        subprocess.run(["git", "ls-files", "--error-unmatch", "--", path],
                       cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
        if not staged and not (ROOT / path).is_file():
            raise ValueError("missing file " + path)
        lines.append(f"- [{path}](../{path})")
    lines += ["", "## Capabilities", ""]
    lines.extend("- " + name for name in doc["provides"])
    lines.extend(["", "Regenerate with `python3 -I scripts/repo_discovery.py build`."])
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["build", "check", "staged"])
    args = parser.parse_args()
    staged = args.action == "staged"
    data = render(staged)
    if args.action == "build":
        (ROOT / INDEX).write_text(data, encoding="utf-8")
    elif read(INDEX, staged) != data:
        parser.error("index stale, rebuild and stage the index with the descriptor")
    print("PASS", args.action)


if __name__ == "__main__":
    main()
