#!/usr/bin/env python3
"""Automatic checks for a proposed change. A person still decides whether to merge it.

Run this from the trusted copy of the project. The proposed files are only read, never run.
Usage: python3 tools/check_submission.py --pr-dir DIR --changed FILE [--author LOGIN] [--offline]
"""
import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from appimagevault import community, scan  # noqa: E402

PREFIX = "appimagevault/data/community/"


def read_proposed(pr_dir, path, limit):
    """Bytes of a proposed file; None if removed. Links pointing elsewhere are refused."""
    root = os.path.realpath(pr_dir)
    full = os.path.join(root, path)
    if os.path.realpath(full) != os.path.normpath(full):
        raise ValueError("links and unusual paths are not allowed")
    if not os.path.lexists(full):
        return None
    if not os.path.isfile(full):
        raise ValueError("not an ordinary file")
    with open(full, "rb") as f:
        data = f.read(limit + 1)
    if len(data) > limit:
        raise ValueError("file is too large")
    return data


def lookup(repo):
    """The app AppImage Vault would list for this project today, or None."""
    good, failed = scan.details(scan.token(), [repo])
    if failed:
        raise RuntimeError("GitHub could not be read: " + failed[0][1])
    built = scan.build(good, {}, time.time())
    return built[0] if built else None


def check(pr_dir, changed, author="", offline=False, find=lookup):
    """Return (errors, notes)."""
    errors, notes = [], []
    outside = [p for p in changed if not p.startswith((PREFIX + "apps/", PREFIX + "icons/"))]
    if outside:
        notes.append(f"REVIEW BY HAND: {len(outside)} changed file(s) are not app submissions, such as {outside[0]!r}.")
        if any(p.startswith((".github/", "tools/", "appimagevault/community.py", "appimagevault/scan.py")) for p in outside):
            notes.append("WARNING: this changes the checks themselves, so a passing result proves nothing.")
    blocked = community.blocked()
    for path in changed:
        if not path.startswith((PREFIX + "apps/", PREFIX + "icons/")):
            continue
        folder, name = path[len(PREFIX):].split("/", 1)
        stem, extension = os.path.splitext(name)
        if "/" in name:
            errors.append(f"{path!r}: files must sit directly in the {folder} folder.")
            continue
        try:
            data = read_proposed(pr_dir, path, community.ICON_LIMIT if folder == "icons" else community.ENTRY_LIMIT)
            if data is None:
                notes.append(f"REVIEW BY HAND: {path!r} is being removed. Check who is asking.")
                continue
            if folder == "icons":
                errors += [f"{path!r}: {p}" for p in community.icon_problems(data, extension)]
                if stem != stem.lower() or "__" not in stem:
                    errors.append(f"{path!r}: name the icon owner__project in lower case.")
                elif author and stem.split("__")[0] != author.lower():
                    notes.append(f"REVIEW BY HAND: ownership of the project for {path!r} is not confirmed.")
                continue
            entry = json.loads(data)
        except (OSError, ValueError) as e:
            errors.append(f"{path!r}: {str(e)[:150]}")
            continue
        problems = community.entry_problems(entry, name)
        if problems:
            errors += [f"{path!r}: {p}" for p in problems]
            continue
        repo = entry["repo"]  # safe to print: it matched the project name pattern
        if repo.lower() in blocked:
            errors.append(f"{repo} is on the block list.")
            continue
        if "submitted_by" in entry and author and entry["submitted_by"].lower() != author.lower():
            errors.append(f"{repo}: `submitted_by` must be the account that opened this request.")
        owner = repo.split("/")[0]
        if author and owner.lower() == author.lower():
            notes.append(f"{repo}: ownership confirmed, the request comes from the project's owner account.")
        else:
            notes.append(f"REVIEW BY HAND: {repo}: ownership is NOT confirmed (for example a team project).")
        if not offline:
            app = find(repo)
            if not app:
                errors.append(f"{repo}: no compatible x86_64 AppImage was found in its recent GitHub releases, "
                              "or the project is archived.")
            elif app["id"].lower() != repo.lower():
                errors.append(f"{repo}: the project now lives at {app['id']}. Use that name.")
            else:
                check_text = "has" if app["sha256"] else "has NO"
                notes.append(f"{repo}: found a compatible AppImage. It {check_text} a download check."
                             + (" Only preview releases were found." if app["prerelease"] else ""))
    listed = {a["id"].lower() for a in json.load(open(os.path.join(community.ROOT, "..", "catalog.json"), encoding="utf-8"))["apps"]}
    for path in changed:
        if path.startswith(PREFIX + "apps/") and path.endswith(".json"):
            repo = os.path.basename(path)[:-5].replace("__", "/", 1)
            if repo in listed:
                notes.append("This project is already listed; the submission would change its details.")
    return errors, notes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pr-dir", required=True)
    ap.add_argument("--changed", required=True)
    ap.add_argument("--author", default="")
    ap.add_argument("--offline", action="store_true")
    args = ap.parse_args()
    with open(args.changed, encoding="utf-8") as f:
        changed = [line.rstrip("\n") for line in f if line.strip()]
    errors, notes = check(args.pr_dir, changed, args.author, args.offline)
    lines = ["## Submission checks", "", "**Failed**" if errors else "**Passed.** A person still needs to review this."]
    lines += [f"- ❌ {e}" for e in errors] + [f"- {n}" for n in notes]
    lines += ["", "These checks do not run the app and do not show that it is safe."]
    report = "\n".join(lines)
    print(report)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(report.replace("<", "&lt;") + "\n")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
