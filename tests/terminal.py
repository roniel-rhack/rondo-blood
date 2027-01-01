"""Exercise the compiled application through a pseudo-terminal and isolated SQLite store."""
import fcntl
import json
import os
from pathlib import Path
import pty
import select
import sqlite3
import struct
import subprocess
import tempfile
import termios
import time

EXE = Path(__file__).resolve().parents[1] / "rondo"


def check(home):
    master, slave = pty.openpty()
    original = termios.tcgetattr(slave)
    env = dict(os.environ, HOME=str(home), RONDO_HOME=str(home), TERM="xterm-256color")

    def resize(rows, cols):
        fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))

    resize(32, 120)
    proc = subprocess.Popen([EXE], stdin=slave, stdout=slave, stderr=slave, env=env, cwd=home)
    output = bytearray()

    def send(keys="", wait=0.16):
        if keys:
            os.write(master, keys.encode())
        stop = time.monotonic() + wait
        while time.monotonic() < stop and select.select([master], [], [], max(0, stop-time.monotonic()))[0]:
            output.extend(os.read(master, 65536))
        assert proc.poll() is None, (proc.returncode, output[-300:])

    def query(sql):
        with sqlite3.connect(home / "todo.db") as db:
            return db.execute(sql).fetchall()

    try:
        send(wait=0.4)
        assert b"Active" in output, output[-300:]
        send("\x1b[<0;12;1M\x1b[<0;12;1m")
        send("a\r")
        assert b"Title is required" in output and not query("select id from tasks")
        send("Review café\tCheck notes\t\x1b[C\r")
        assert query("select title, description, priority from tasks") == [("Review café", "Check notes", 2)], output[-450:]
        send("tRun tests\r")
        assert not query("select id from subtasks")
        send("Then publish\x13")
        send("2s")
        assert query("select title,completed from subtasks") == [("Run tests\nThen publish", 1)]
        send("naReady\x13")
        assert query("select body from task_notes") == [("Ready",)]
        send("1s")
        assert query("select status from tasks") == [(1,)]
        send("\x1a")
        assert query("select status from tasks") == [(0,)]
        send("d")
        send("y")
        assert query("select count(*) from tasks") == [(0,)]
        send("\x1a")
        assert query("select title from tasks") == [("Review café",)]
        send("+Second #release !p4 due:tmrw")
        send("\x1b")
        assert query("select count(*) from tasks") == [(1,)]
        send("+\r")
        assert query("select title,priority from tasks order by id desc limit 1") == [("Second", 3)]
        send("vj\r")
        send("\t")
        assert b"Subtasks" in output
        send("\x1b")
        send("add tag\r")
        send("shared\r")
        assert query("select count(*) from tags where name='shared'") == [(2,)]
        send("\x1a")
        assert query("select count(*) from tags where name='shared'") == [(0,)]
        send("Lespa\r")
        send("Lclaro\r")
        assert json.loads((home / "appearance.json").read_text()) == {"theme":"light","language":"es"}
        send("Lenglish\r")
        send("\t\t\t")
        send("aDaily update\x13")
        assert query("select body from journal_entries") == [("Daily update",)]
        send("h")
        assert query("select hidden from journal_notes") == [(0,)]
        send("y")
        assert query("select hidden from journal_notes") == [(1,)]
        send("H")
        send("X\t\x1b[C\t\x1b[C\r")
        exported = list((home / "exports").glob("*.json"))
        assert len(exported) == 1
        assert "Review café" in exported[0].read_text()
        assert "Daily update" not in exported[0].read_text()
        resize(18, 50)
        send("2")
        for key in ["?", "G", "X", "P"]:
            send(key)
            send("\x1b")
        send("p")
        send("py")
        assert query("select count(*) from focus_sessions") == [(1,)]
        os.write(master, b"q")
        assert proc.wait(timeout=3) == 0
        restored = termios.tcgetattr(slave)
        # macOS can mark buffered input for reprocessing when canonical mode returns.
        for settings in (restored, original):
            settings[3] &= ~getattr(termios, "PENDIN", 0)
        assert restored == original
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        os.close(master)
        os.close(slave)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        check(Path(tmp))
    print("Terminal interaction and mode restoration passed")
