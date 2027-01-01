"""Generate only synthetic data in a newly created benchmark directory."""
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sqlite3
import subprocess

SENTENCE = ("Check that a long description stays readable when the panel is narrow, "
            "including accents like café, wide characters like 東京 and emoji 🧭. ")


def prepare(home: Path, exe: Path, count: int, stress=False):
    home.mkdir()
    db = home / ".todo-app" / "todo.db"
    env = dict(os.environ, HOME=str(home), RONDO_HOME=str(db.parent),
               RONDO_DB=str(db), TERM="xterm-256color", COLORTERM="truecolor")
    db.parent.mkdir()
    subprocess.run([exe, "list", "--json"], env=env, stdout=subprocess.DEVNULL,
                   cwd=home, check=True, timeout=10)
    with sqlite3.connect(db) as conn:
        columns = {row[1] for row in conn.execute("pragma table_info(tasks)")}
        for table in ("task_dependencies", "tags", "subtasks", "task_notes", "time_logs",
                      "journal_entries", "journal_notes", "tasks"):
            conn.execute(f"delete from {table}")
        base = datetime(2026, 9, 30, 12, tzinfo=timezone.utc)
        updated = ",updated_at" if "updated_at" in columns else ""
        for i in range(1, count + 1):
            title = f"Review item {i:04} for the release"
            desc = SENTENCE if i % 5 == 0 else f"Review notes for item {i}."
            if stress and i in (1, 2, 16):
                desc = "# Review checklist\n" + "\n".join(
                    f"{j:03} {SENTENCE}" for j in range(1, 101)) + "\nEND OF DESCRIPTION"
                title += " — " + SENTENCE
            stamp = (base - timedelta(minutes=i)).strftime("%Y-%m-%dT%H:%M:%SZ")
            values = [i, title, desc, i % 2, (i+1) % 4, stamp, "{}"]
            if updated:
                values.append(stamp)
            conn.execute(f"insert into tasks(id,title,description,status,priority,created_at,metadata{updated}) "
                         f"values({','.join('?' * len(values))})", values)
            conn.execute("insert into tags(task_id,name) values(?,?)", (i, f"team-{i%4}"))
            for k in range(24 if stress and i == 1 else 2):
                sub = f"Step {k+1} of item {i}"
                if stress and i == 1 and k == 0:
                    sub += " " + SENTENCE * 3 + "\nFinal line"
                conn.execute("insert into subtasks(task_id,title,completed,position) values(?,?,?,?)",
                             (i, sub, int(k == 1), k))
        conn.commit()
        conn.execute("pragma wal_checkpoint(truncate)")
    subprocess.run([exe, "list", "--json"], env=env, stdout=subprocess.DEVNULL,
                   cwd=home, check=True, timeout=30)
    return env
