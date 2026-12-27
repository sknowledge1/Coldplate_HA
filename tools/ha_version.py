"""Resolve the exact Home Assistant Core and Python versions for validation."""

import argparse
import json
import re
from pathlib import Path
from urllib.request import urlopen


def resolve(target):
    url = "https://pypi.org/pypi/homeassistant"
    if target == "minimum":
        minimum = json.loads(Path("hacs.json").read_text())["homeassistant"]
        url += f"/{minimum}"
    with urlopen(f"{url}/json", timeout=30) as response:
        info = json.load(response)["info"]
    version = info["version"]
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise ValueError(f"Expected a stable Home Assistant version, got {version}")
    python = re.search(r">=\s*(\d+\.\d+)", info["requires_python"])
    if not python:
        raise ValueError(f"Unknown Python requirement: {info['requires_python']}")
    return version, python[1]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", choices=["minimum", "latest"])
    parser.add_argument("--github-output", type=Path)
    args = parser.parse_args()
    version, python = resolve(args.target)
    print(version)
    if args.github_output:
        with args.github_output.open("a") as output:
            print(f"version={version}", file=output)
            print(f"python={python}", file=output)
