"""Exercise the checks used before drafting a GitHub release."""

import pytest

from tools.release_notes import release_notes

PENDING = "## [Unreleased]\n\n"
HEADER = "**v0.10.0** · 2 changes from 1 contributor"
HIGHLIGHT = "- **Reconfigure.** Keep the key when the PC moves."
HISTORY = """<details>
<summary>Full changelog</summary>

### What's Changed

- Keep the saved key in Reconfigure.

</details>"""
NOTES = f"{HIGHLIGHT}\n\n{HISTORY}"
LATEST = f"## {HEADER} · 2026-12-12\n\n{NOTES}\n\n"
OLDER = (
    "## **v0.9.0** · 1 change from 1 contributor · 2026-12-11\n\n"
    "- **Manual pairing.** Pair by address.\n\n"
    f"{HISTORY}\n"
)


def test_before_first_release():
    assert release_notes(PENDING + NOTES, "0.1.0") == ""
    with pytest.raises(ValueError, match="Unreleased"):
        release_notes(PENDING + NOTES, "0.1.0", "v0.1.0")
    with pytest.raises(ValueError, match="dated"):
        release_notes(PENDING, "0.1.0", "v0.1.0")


def test_only_latest_notes_are_drafted():
    text = PENDING + LATEST + OLDER
    assert release_notes(text, "0.10.0", "v0.10.0") == f"{HEADER}\n\n{NOTES}"
    with pytest.raises(ValueError, match="tag"):
        release_notes(text, "0.10.0", "v0.9.0")
    with pytest.raises(ValueError, match="manifest"):
        release_notes(text, "0.11.0", "v0.11.0")


@pytest.mark.parametrize(
    "text",
    [
        LATEST,
        PENDING + LATEST + LATEST,
        PENDING + LATEST + OLDER.replace("0.9.0", "0.11.0"),
        PENDING + LATEST + OLDER.replace("12-11", "12-13"),
        PENDING + LATEST.replace("12-12", "02-30"),
        PENDING + LATEST.replace("2026-12-12", "today"),
        PENDING + LATEST.replace(HEADER, "**v0.10.0**"),
        PENDING + LATEST.replace(HIGHLIGHT, ""),
        PENDING + LATEST.replace(HISTORY, ""),
        PENDING + LATEST.replace("</details>", ""),
    ],
)
def test_invalid_history(text):
    with pytest.raises(ValueError):
        release_notes(text, "0.10.0")
