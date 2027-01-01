"""Compare release binaries on equivalent, temporary databases. macOS, Python 3.11+."""
import argparse
import ctypes
import json
import os
from pathlib import Path
import pty
import re
import select
from statistics import median
import tempfile
import termios
from time import monotonic

from workload import prepare

lib = ctypes.CDLL("/usr/lib/libproc.dylib")


clock = (ctypes.c_uint32 * 2)()
ctypes.CDLL(None).mach_timebase_info(clock)
tick_ms = clock[0] / clock[1] / 1e6


def usage(pid):
    # PROC_PIDTASKINFO begins with virtual bytes, resident bytes, user and system ticks.
    data = (ctypes.c_uint64 * 32)()
    if lib.proc_pidinfo(pid, 4, 0, data, 96) < 32:
        raise RuntimeError("Cannot read process resource counters")
    return data[1]/2**20, (data[2]+data[3])*tick_ms


def sample(exe, home, env, idle, steps):
    start = monotonic()
    pid, fd = pty.fork()
    if not pid:
        termios.tcsetwinsize(0, (32, 120))
        os.chdir(home)
        os.execve(exe, [exe], env)
    seen = bytearray()

    def read(timeout):
        if select.select([fd], [], [], max(timeout, 0))[0]:
            block = os.read(fd, 65536)
            if not block:
                raise RuntimeError(("Premature TUI exit", seen[-240:]))
            seen.extend(block)
            if b"\x1b[6n" in block:
                os.write(fd, b"\x1b[1;1R")
            if b"\x1b]11;?" in block:
                os.write(fd, b"\x1b]11;rgb:0000/0000/0000\x1b\\")
            return True
        return False

    def drain(seconds):
        until = monotonic()+seconds
        while monotonic() < until:
            read(until-monotonic())

    status = None
    try:
        while b"Review item" not in seen:
            if monotonic()-start > 8:
                raise RuntimeError(("No visible tasks", seen[:150], seen[-160:]))
            read(.05)
        first = (monotonic()-start)*1000
        drain(.25)
        rss, cpu0 = usage(pid)
        drain(idle)
        rss2, cpu1 = usage(pid)
        seen.clear()
        for _ in range(steps):
            os.write(fd, b"j")
            drain(.055)
        drain(.25)
        rss3, cpu2 = usage(pid)
        # Require a changed task list, not just a timer or background repaint.
        if not re.search(rb'(Review item|item 00|00[12][0-9])', seen):
            raise RuntimeError(("Navigation not observed", seen[:160], seen[-160:]))
        os.write(fd, b"q")
        until = monotonic()+3
        while monotonic() < until:
            child, code, ru = os.wait4(pid, os.WNOHANG)
            if child:
                status = code
                break
            if select.select([fd], [], [], .02)[0]:
                os.read(fd, 65536)
        if status != 0:
            raise RuntimeError(("Failed to exit", status, seen[-180:]))
        return dict(first_ms=first, idle_mib=rss2, idle_pct=(cpu1-cpu0)/idle/10,
                    nav_ms=cpu2-cpu1, nav_mib=rss3, peak_mib=ru.ru_maxrss/2**20)
    finally:
        if status is None:
            os.kill(pid, 9)
            os.waitpid(pid, 0)
        os.close(fd)


def run():
    parser = argparse.ArgumentParser()
    parser.add_argument("executables", nargs="+", type=Path)
    parser.add_argument("--tasks", nargs="+", type=int, default=[100, 1000])
    parser.add_argument("--rounds", type=int, default=5)
    parser.add_argument("--idle", type=float, default=1.0)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as root:
        for count in args.tasks:
            apps = []
            for i, path in enumerate(args.executables):
                home = Path(root)/f"{count}-{i}"
                exe = path.resolve()
                env = prepare(home, exe, count)
                apps.append((exe, home, env, []))
            for i in range(args.rounds+1):
                for exe, home, env, rows in apps:
                    row = sample(exe, home, env, args.idle, 30)
                    if i:
                        rows.append(row)
                apps = apps[1:] + apps[:1]
            for exe, _, _, rows in apps:
                result = {k: round(median(r[k] for r in rows), 3) for k in rows[0]}
                print(json.dumps(dict(exe=exe.name, tasks=count, **result)), flush=True)


if __name__ == "__main__":
    run()
