"""Apps submitted by developers, and the block list. Each submission is reviewed before it is merged.

Submissions are data only. Nothing in them is ever run.
"""
import json
import os
import re

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "community")
CATEGORIES = ("Games", "AI", "Media", "Graphics", "Developer", "Internet", "Office", "Security", "System",
              "Education", "Utilities")
REPO_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9._-]+$")
REQUIRED = {"repo": 140, "name": 60, "description": 200, "category": 20}  # field: longest allowed
OPTIONAL = {"beta", "submitted_by"}
ICON_TYPES = {".svg": "image/svg+xml", ".png": "image/png"}
ICON_LIMIT = 200_000
ENTRY_LIMIT = 4_000
BETA_NOTE = "This app is still in beta. The developer will be adding updates periodically."


def file_stem(repo):
    return repo.lower().replace("/", "__")


def entry_problems(entry, filename):
    """Everything wrong with one submission, as readable sentences. An empty list means it is well formed."""
    if not isinstance(entry, dict):
        return ["The file must contain one JSON object."]
    problems = []
    unknown = set(entry) - set(REQUIRED) - OPTIONAL
    if unknown:
        problems.append("Unknown fields: " + ", ".join(sorted(map(repr, unknown))))
    for key, longest in REQUIRED.items():
        value = entry.get(key)
        if not isinstance(value, str) or not value.strip() or len(value) > longest:
            problems.append(f"`{key}` is required: text of at most {longest} characters.")
        elif not value.isprintable():
            problems.append(f"`{key}` must be a single line of ordinary text.")
    if problems:
        return problems
    if not REPO_RE.match(entry["repo"]):
        problems.append("`repo` must look like owner/project.")
    elif filename != file_stem(entry["repo"]) + ".json":
        problems.append("The file must be named after the project: " + file_stem(entry["repo"]) + ".json")
    if entry["category"] not in CATEGORIES:
        problems.append("`category` must be one of: " + ", ".join(CATEGORIES))
    if "beta" in entry and not isinstance(entry["beta"], bool):
        problems.append("`beta` must be true or false.")
    if "submitted_by" in entry and not (isinstance(entry["submitted_by"], str)
                                        and re.fullmatch(r"[A-Za-z0-9-]{1,39}", entry["submitted_by"])):
        problems.append("`submitted_by` must be a GitHub user name.")
    return problems


def icon_problems(data, extension):
    if extension not in ICON_TYPES:
        return ["Icons must be .svg or .png files."]
    if len(data) > ICON_LIMIT:
        return [f"The icon is larger than {ICON_LIMIT // 1000} KB."]
    if extension == ".png":
        return [] if data.startswith(b"\x89PNG\r\n\x1a\n") else ["The .png file is not a PNG image."]
    text = data.decode("utf-8", "replace").lower()
    if "<svg" not in text:
        return ["The .svg file is not an SVG image."]
    unsafe = re.search(r"<script|<!doctype|<!entity|<foreignobject|\son\w+\s*=|javascript:|@import|"
                       r"(?:href\s*=\s*[\"']|url\(\s*[\"']?)(?!#)", text)
    return ["The SVG must not contain scripts, event handlers or links to anything outside the file."] if unsafe else []


def _read_json(path, limit):
    with open(path, "rb") as f:
        data = f.read(limit + 1)
    if len(data) > limit:
        raise ValueError("file is too large")
    return json.loads(data)


def load(root=ROOT):
    """Well formed submissions by lower-case project name. Broken files are skipped."""
    out, folder = {}, os.path.join(root, "apps")
    try:
        names = sorted(os.listdir(folder))
    except OSError:
        return out
    for name in names:
        if not name.endswith(".json"):
            continue
        try:
            entry = _read_json(os.path.join(folder, name), ENTRY_LIMIT)
        except (OSError, ValueError):
            continue
        if not entry_problems(entry, name):
            out[entry["repo"].lower()] = entry
    return out


def blocked(root=ROOT):
    """Lower-case names of projects that must not be listed. A broken block list is an error, not an empty list."""
    try:
        data = _read_json(os.path.join(root, "blocklist.json"), 1_000_000)
    except FileNotFoundError:
        return set()
    return {item["repo"].lower() for item in data["blocked"]}


def submitted_by_owner(entry):
    return entry.get("submitted_by", "").lower() == entry["repo"].split("/")[0].lower()
