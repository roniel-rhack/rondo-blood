"""Render the tap formula from a stable version and the release checksum manifest."""
from pathlib import Path
import re
import sys


def render(version, checksums):
    version = version.removeprefix("v")
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version):
        raise ValueError("Expected a stable release version")
    formula = Path(__file__).with_name("rondo-blood.rb.in").read_text()
    formula = formula.replace("@VERSION@", version)
    for target in ("darwin-arm64", "linux-amd64"):
        name = f"rondo-blood-{target}.tar.gz"
        values = re.findall(r"^([0-9a-f]{64})  " + re.escape(name) + "$", checksums, re.M)
        if len(values) != 1:
            raise ValueError(f"Expected one SHA-256 for {name}")
        formula = formula.replace("@" + target.upper().replace("-", "_") + "@", values[0])
    return formula


if __name__ == "__main__":
    print(render(sys.argv[1], Path(sys.argv[2]).read_text()), end="")
