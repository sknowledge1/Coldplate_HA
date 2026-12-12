"""Check the changelog, or print the release notes for a proposed tag."""

import argparse
import json
import re
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NUMBER = r"(?:0|[1-9][0-9]*)"
VERSION = rf"{NUMBER}\.{NUMBER}\.{NUMBER}"
RELEASE = re.compile(
    rf"(\*\*v({VERSION})\*\* · [1-9][0-9]* changes? from [0-9]+ contributors?)"
    r" · ([0-9]{4}-[0-9]{2}-[0-9]{2})"
)


def release_notes(changelog: str, version: str, tag: str | None = None) -> str:
    """Validate newest-first release sections and isolate the tagged notes."""
    if not re.fullmatch(VERSION, version):
        raise ValueError("Expected X.Y.Z in manifest.json")
    if tag is not None and tag != f"v{version}":
        raise ValueError(f"Expected tag v{version} for manifest.json")

    _, *sections = re.split(r"^## ", changelog, flags=re.MULTILINE)
    if not sections or sections[0].partition("\n")[0] != "[Unreleased]":
        raise ValueError("Start CHANGELOG.md entries with ## [Unreleased]")
    pending = sections[0].partition("\n")[2].strip()
    if tag is not None and pending:
        raise ValueError(
            "Move Unreleased changes into the dated release before tagging"
        )

    previous = None
    latest = ""
    for section in sections[1:]:
        heading, _, body = section.partition("\n")
        match = RELEASE.fullmatch(heading)
        if not match:
            raise ValueError(
                "Expected ## **vX.Y.Z** · N changes from M contributors · YYYY-MM-DD, "
                f"got ## {heading}"
            )
        header, number, day = match.groups()
        current = tuple(map(int, number.split("."))), date.fromisoformat(day)
        if previous is None:
            if number != version:
                raise ValueError(
                    f"Latest changelog entry must match manifest {version}"
                )
            # GitHub already displays the publication date.
            latest = f"{header}\n\n{body.strip()}"
        elif current[0] >= previous[0] or current[1] > previous[1]:
            raise ValueError(f"Out of order or duplicate release {heading}")
        highlights, _, history = body.partition("<details>")
        if not re.search(r"^- \*\*.+\.\*\* \S", highlights, flags=re.MULTILINE):
            raise ValueError(f"Missing changelog highlights for {number}")
        history = history.strip()
        if not (
            history.startswith("<summary>Full changelog</summary>")
            and history.endswith("</details>")
        ):
            raise ValueError(f"Missing or unclosed full changelog for {number}")
        previous = current

    if tag is not None and not latest:
        raise ValueError(f"Add a dated changelog entry for {version}")
    return latest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tag", nargs="?", help="release tag, e.g. v0.5.0")
    args = parser.parse_args()
    manifest = ROOT / "custom_components/coldplate/manifest.json"
    version = json.loads(manifest.read_text(encoding="utf-8"))["version"]
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    try:
        notes = release_notes(changelog, version, args.tag)
    except ValueError as error:
        parser.error(str(error))
    if args.tag:
        minimum = json.loads((ROOT / "hacs.json").read_text())["homeassistant"]
        url = f"https://github.com/sknowledge1/Coldplate_HA/blob/{args.tag}/README.md"
        print(notes)
        if f"Home Assistant {minimum}" not in " ".join(notes.split()):
            print(f"\nRequires Home Assistant {minimum} or newer and Coldplate API v1.")
        print(f"\n[Installation and pairing]({url}#install)")


if __name__ == "__main__":
    main()
