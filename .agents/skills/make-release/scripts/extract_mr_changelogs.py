"""Extract changelog entries from merged GitLab MR descriptions into a CHANGELOG.md draft.

Intended as a lightweight, transparent helper for the make-release skill:
1. Finds all merged MRs in a git commit range (e.g. ``v0.2.1..origin/development``) so none are
   missed even when ``Changelog:`` commit trailers are absent.
2. Fetches each MR's title, author, URL, and description via ``glab api``.
3. Parses the ``## ... Changelog`` section into the four canonical CHANGELOG.md categories
   (``Breaking Changes``, ``New Features``, ``Bug Fixes``, ``Internal Changes``) and appends
   ``([!IID](url)) @author`` to each entry.
4. Lists any MRs whose changelog section was empty or unparsed at the bottom so the agent
   (or maintainer) can review them in the final sanity-check pass.

Error handling is intentionally minimal; the agent handles edge cases and final curation.
"""

# Standalone CLI helper (not a package) invoking git and glab from PATH.
# ruff: noqa: INP001, S603, S607

import argparse
import json
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

CATEGORIES = ("Breaking Changes", "New Features", "Bug Fixes", "Internal Changes")

# Map MR-template category labels to the four canonical CHANGELOG.md sections.
CATEGORY_MAP = {
    "breaking": "Breaking Changes",
    "behavior": "Breaking Changes",
    "feature": "New Features",
    "added": "New Features",
    "bug": "Bug Fixes",
    "fix": "Bug Fixes",
    "internal": "Internal Changes",
    "test": "Internal Changes",
    "doc": "Internal Changes",
    "ci": "Internal Changes",
    "chore": "Internal Changes",
}

EMPTY_VALUES = {"", "-", "…", "...", "none", "none.", "n/a", "*(none)*", "(none)"}


def map_category(label: str) -> str | None:
    lower = label.lower()
    for key, canonical in CATEGORY_MAP.items():
        if key in lower:
            return canonical
    return None


def fetch_mrs(rev_range: str) -> list[dict]:
    """Collect MR IIDs from merge commits in ``rev_range`` and fetch metadata via glab."""
    log = subprocess.check_output(
        ["git", "log", rev_range, "--merges", "--format=%B%x1e"],
        text=True,
    )
    iids: list[int] = []
    for entry in log.split("\x1e"):
        match = re.search(r"See merge request [^!\s]+!(\d+)", entry)
        if match and int(match.group(1)) not in iids:
            iids.append(int(match.group(1)))

    mrs = []
    for iid in iids:
        raw = subprocess.check_output(
            ["glab", "api", f"projects/:id/merge_requests/{iid}"],
            text=True,
        )
        data = json.loads(raw)
        mrs.append(
            {
                "iid": data["iid"],
                "title": data["title"],
                "author": data["author"]["username"],
                "web_url": data["web_url"],
                "description": data.get("description") or "",
            }
        )
    return mrs


def clean_text(text: str) -> str:
    # Strip HTML comments, collapse internal newlines from wrapped bullets, and trim whitespace.
    text = re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)
    return re.sub(r"\s+", " ", text).strip()


def extract_entries(description: str) -> dict[str, list[str]]:
    """Extract bullet items from the ``## ... Changelog`` section of an MR description."""
    text = description.replace("\r\n", "\n")
    match = re.search(
        r"^##\s+[^\n]*changelog[^\n]*\n(.*?)(?=^##\s|\n---|\Z)",
        text,
        flags=re.IGNORECASE | re.MULTILINE | re.DOTALL,
    )
    if not match:
        return {}

    section = re.sub(r"<!--.*?-->", "", match.group(1), flags=re.DOTALL)
    extracted: dict[str, list[str]] = {cat: [] for cat in CATEGORIES}
    current_cat: str | None = None

    for raw_line in section.splitlines():
        line = raw_line.rstrip()
        stripped = line.strip()
        if not stripped or re.match(r"^Closes\s+#", stripped, flags=re.IGNORECASE):
            continue

        # Format A: level-3 heading like "### Breaking Changes"
        h3 = re.match(r"^###\s+(.+)$", stripped)
        if h3:
            current_cat = map_category(h3.group(1))
            continue

        # Format B: bold category bullet like "- **Bugfixes**:" or "- **Bugfixes**: Fixed ..."
        bold_cat = re.match(r"^[-*]\s+\*\*([^*]+?)\*\*:?\s*(.*)$", stripped)
        if bold_cat:
            mapped = map_category(bold_cat.group(1))
            if mapped:
                current_cat = mapped
                inline = clean_text(bold_cat.group(2).lstrip(":").strip())
                if inline.lower() not in EMPTY_VALUES:
                    extracted[current_cat].append(inline)
                continue

        # Bullet item under the active category
        bullet = re.match(r"^\s*[-*]\s+(.*)$", line)
        if bullet and current_cat:
            item = clean_text(bullet.group(1))
            if item.lower() not in EMPTY_VALUES:
                extracted[current_cat].append(item)
            continue

        # Continuation line of a wrapped bullet
        if current_cat and extracted[current_cat] and not stripped.startswith("#"):
            extracted[current_cat][-1] = clean_text(f"{extracted[current_cat][-1]} {stripped}")

    return {cat: items for cat, items in extracted.items() if items}


def render(version: str, mrs: list[dict]) -> str:
    grouped: dict[str, list[str]] = {cat: [] for cat in CATEGORIES}
    unparsed: list[dict] = []

    for mr in mrs:
        ref = f"([!{mr['iid']}]({mr['web_url']})) @{mr['author']}"
        entries = extract_entries(mr["description"])
        if not entries:
            unparsed.append(mr)
            continue
        for cat, items in entries.items():
            for item in items:
                grouped[cat].append(f"- {item} {ref}")

    lines = [f"# Release {version} ({date.today().isoformat()})", ""]
    for cat in CATEGORIES:
        if grouped[cat]:
            lines.append(f"## {cat}")
            lines.append("")
            lines.extend(grouped[cat])
            lines.append("")

    if unparsed:
        lines.append("---")
        lines.append("")
        lines.append("## Unparsed / Empty Changelog Sections (Review in Sanity Check)")
        lines.append("")
        lines.extend(f"- {mr['title']} ([!{mr['iid']}]({mr['web_url']})) @{mr['author']}" for mr in unparsed)
        lines.append("")

    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rev_range", nargs="?", help="Git range, e.g. v0.2.1..origin/development")
    parser.add_argument("--version", required=True, help="Target release version X.Y.Z")
    parser.add_argument("--from-json", help="Optional pre-fetched MR JSON file instead of querying git/glab")
    args = parser.parse_args()

    if args.from_json:
        mrs = json.loads(Path(args.from_json).read_text(encoding="utf-8"))
    elif args.rev_range:
        mrs = fetch_mrs(args.rev_range)
    else:
        parser.error("Provide either rev_range or --from-json")

    sys.stdout.write(render(args.version, mrs))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
