"""Check the changelog, or print the GitHub release notes for a proposed tag."""

import argparse
import json
import re
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = "https://github.com/sknowledge1/Coldplate_HA"
NUMBER = r"(?:0|[1-9][0-9]*)"
VERSION = rf"{NUMBER}\.{NUMBER}\.{NUMBER}"
RELEASE = re.compile(rf"\[({VERSION})\] - ([0-9]{{4}}-[0-9]{{2}}-[0-9]{{2}})")
GROUPS = ("Changed", "Added", "Removed", "Fixed")
REFERENCE = re.compile(
    rf"\[#(?P<ticket>\d+)\]\({re.escape(REPO)}/(?:pull|issues)/(?P=ticket)\)"
    rf"|\[`(?P<sha>[0-9a-f]{{7,40}})`\]\({re.escape(REPO)}/commit/(?P=sha)[0-9a-f]*\)"
)


def check_entry(body: str, version: str) -> None:
    """Check the optional notice and ordered groups of linked changes."""
    notice, *groups = re.split(r"^### ", body, flags=re.MULTILINE)
    if not body or (notice.strip() and not re.fullmatch(r"_.+_", notice.strip())):
        raise ValueError(f"Expected a change group or italic notice for {version}")

    previous = -1
    count = 0
    for group in groups:
        name, _, items = group.partition("\n")
        if name not in GROUPS or GROUPS.index(name) <= previous:
            raise ValueError(f"Use {', '.join(GROUPS)} in order for {version}")
        previous = GROUPS.index(name)
        if not items.strip():
            raise ValueError(f"Empty {name} group for {version}")
        for line in items.splitlines():
            if not line:
                continue
            change = re.fullmatch(r"- (?:\*\*Breaking:\*\* )?([A-Z].*) \((.+)\)", line)
            if not change or not all(
                REFERENCE.fullmatch(ref) for ref in change[2].split(", ")
            ):
                raise ValueError(
                    f"Expected one linked change per line for {version}: {line}"
                )
            if len(change[1]) > 90:
                raise ValueError(f"Keep changes to 90 characters before links: {line}")
            count += 1
    if count > 25:
        raise ValueError(f"Keep {version} to at most 25 changes")


def release_notes(changelog: str, version: str, tag: str | None = None) -> str:
    """Validate the release history and extract the latest entry without its links footer."""
    if not re.fullmatch(VERSION, version):
        raise ValueError("Expected X.Y.Z in manifest.json")
    if tag is not None and tag != f"v{version}":
        raise ValueError(f"Expected tag v{version} for manifest.json")

    entries, *links = re.split(r"(?=^\[)", changelog, flags=re.MULTILINE)
    title, *sections = re.split(r"^## ", entries, flags=re.MULTILINE)
    if title.strip() != "# Changelog" or not sections:
        raise ValueError("Start CHANGELOG.md with # Changelog and a dated release")

    previous = None
    latest = ""
    expected_links = []
    for section in sections:
        heading, _, body = section.partition("\n")
        match = RELEASE.fullmatch(heading)
        if not match:
            raise ValueError(f"Expected ## [X.Y.Z] - YYYY-MM-DD, got ## {heading}")
        number, day = match.groups()
        current = tuple(map(int, number.split("."))), date.fromisoformat(day)
        if previous is None:
            if number != version:
                raise ValueError(
                    f"Latest changelog entry must match manifest {version}"
                )
            latest = body.strip()
        elif current[0] >= previous[0] or current[1] > previous[1]:
            raise ValueError(f"Out of order or duplicate release {heading}")
        check_entry(body.strip(), number)
        expected_links.append(f"[{number}]: {REPO}/releases/tag/v{number}")
        previous = current

    if [link.strip() for link in links] != expected_links:
        raise ValueError(
            "End CHANGELOG.md with one release link per version, newest first"
        )
    return latest


def github_notes(entry: str, tag: str, minimum: str) -> str:
    """Wrap the changelog entry with the integration's introduction and downloads."""
    intro = (
        "Monitor your Linux PC and its OCTO in Home Assistant over the local network. "
        "Tested with Coldplate's demo."
    )
    if f"Home Assistant {minimum}" not in entry:
        intro += f" Requires Home Assistant {minimum} or newer and Coldplate API v1."
    return f"""{intro}

{entry}

### Downloads

- `coldplate.zip` contains the integration. Extract it into your Home Assistant configuration directory and restart Home Assistant.
- `SHA256SUMS` lets you check the ZIP with `sha256sum -c SHA256SUMS` before extracting it.

[Changelog]({REPO}/blob/main/CHANGELOG.md) · [Installation and pairing]({REPO}/blob/{tag}/README.md#install)"""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tag", nargs="?", help="release tag, e.g. v0.5.0")
    args = parser.parse_args()
    manifest = ROOT / "custom_components/coldplate/manifest.json"
    version = json.loads(manifest.read_text(encoding="utf-8"))["version"]
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    try:
        entry = release_notes(changelog, version, args.tag)
    except ValueError as error:
        parser.error(str(error))
    if args.tag:
        minimum = json.loads((ROOT / "hacs.json").read_text())["homeassistant"]
        print(github_notes(entry, args.tag, minimum))


if __name__ == "__main__":
    main()
