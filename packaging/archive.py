"""Package only the native executable and required notices, then test the archive."""
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

TARGETS = {("Darwin", "arm64"): "darwin-arm64", ("Linux", "x86_64"): "linux-amd64"}


def package(target):
    if target != TARGETS.get((platform.system(), platform.machine())):
        raise SystemExit("Build the archive on its native runner")
    version = re.search(r'toolchain: "([0-9.]+)"', Path("package.blood").read_text())[1]
    toolchain = Path.home() / ".blood" / "toolchains" / f"v{version}"
    files = {
        "rondo-blood": Path("rondo"),
        "LICENSE": Path("LICENSE"),
        "blood/LICENSE": toolchain / "LICENSE",
        "blood/THIRD-PARTY-NOTICES.md": toolchain / "THIRD-PARTY-NOTICES.md",
        "blood/UNICODE-LICENSE.txt": toolchain / "UNICODE-LICENSE.txt",
    }
    output = Path("dist") / f"rondo-blood-{target}.tar.gz"
    output.parent.mkdir(exist_ok=True)
    with tarfile.open(output, "w:gz") as archive:
        for name, path in files.items():
            info = archive.gettarinfo(str(path), name)
            if not info.isfile():
                raise SystemExit(f"Expected a regular file for {name}")
            info.uid = info.gid = 0
            info.uname = info.gname = ""
            info.mode = 0o755 if name == "rondo-blood" else 0o644
            with path.open("rb") as content:
                archive.addfile(info, content)

    with TemporaryDirectory() as tmp, tarfile.open(output) as archive:
        archive.extractall(tmp, filter="data")
        exe = Path(tmp) / "rondo-blood"
        env = dict(os.environ, HOME=tmp, RONDO_HOME=str(Path(tmp) / "data"))
        result = subprocess.check_output([exe, "list", "--json"], env=env, text=True, cwd=tmp)
        if result.strip() != "[]":
            raise SystemExit("Unexpected list output from packaged executable")
    print(output)


if __name__ == "__main__":
    package(sys.argv[1])
