"""Compare the two command lines using a new, disposable SQLite database."""
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent.parent
BLOOD = HERE / "rondo"
GO = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE.parent / "rondo" / "rondo"


def check(home):
    data = home / ".todo-app"
    env = dict(os.environ, HOME=str(home), RONDO_HOME=str(data))

    def run(*args, exe=BLOOD, success=True, stdin=""):
        result = subprocess.run([exe, *args], env=env, cwd=home, input=stdin,
                                text=True, capture_output=True, timeout=10)
        assert (result.returncode == 0) == success, (args, result.stdout, result.stderr)
        return result.stdout.rstrip()

    def both(*args):
        left = json.loads(run(*args, "--json", exe=GO))
        right = json.loads(run(*args, "--json"))
        if args[0] == "list":
            # The Go store does not specify ordering for creation-time ties.
            left.sort(key=lambda t: t["id"])
            right.sort(key=lambda t: t["id"])
            # Go loses details when a filter excludes the other end of an edge.
            for row in left:
                for ref in row["blocks_detail"] + row["blocked_by_detail"]:
                    if ref["status"] == "Unknown":
                        other = json.loads(run("show", str(ref["id"]), "--json", exe=GO))
                        ref.update(title=other["title"], status=other["status"])
        assert left == right, (args, left, right)
        return right

    run("--read-only", "list", success=False)
    assert not data.exists()
    run("add", "Write docs", "--tags", "work,cli", "--due", "2026-03-01",
        "--priority", "high", "--desc", "Test 'quotes' and ñ", "--meta", "owner=me", exe=GO)
    assert run("add", "Release", "--blocks", "1", "--recur", "weekly", "-q") == "2"
    run("edit", "1", "--meta", "lang=en")
    run("subtask", "add", "1", "Prepare examples")
    run("subtask", "done", "1", "1", exe=GO)
    run("note", "add", "1", "Ready")
    run("timelog", "add", "1", "1h30m", "--note", "Editing")
    run("status", "1", "active")
    run("journal", "First line\nSecond line")
    run("focus", "start", "--task-id", "1", "--duration", "25m")
    run("config", "set", "time_format", "24h")
    for command in ["show 1", "show 2", "list", "list --tag WORK --meta owner=me",
                    "list --status active", "list --priority high", "list --search quotes",
                    "list --overdue", "list --due-before 2026-05-01", "subtask list 1",
                    "note list 1", "timelog list 1", "timelog summary", "journal list",
                    "journal show", "focus stats", "focus status", "stats", "config list"]:
        both(*command.split())
    run("edit", "1", "--title", "Wrong", "--blocks", "2", success=False)
    run("delete", "2", "--force", success=False)
    run("delete", "1", success=False)
    run("delete", "1", "--force=false", success=False)
    run("delete", "1", "2", "--force", success=False)
    run("edit", "2", "--due", "2026-02-30", success=False)
    run("subtask", "delete", "2", "1", "--force", success=False)
    assert both("show", "1")["title"] == "Write docs"
    assert json.loads(run("list", "--search", "ready", "--fuzzy", "--json"))[0]["id"] == 1
    run("journal", "hide", "today")
    assert not json.loads(run("journal", "list", "--json"))
    both("journal", "list", "--hidden")
    full = json.loads(run("--read-only", "export", "--format", "full-json", "--journal"))
    assert full["journal"] == [] and full["version"] == 1
    tasks = {t["id"]: t for t in full["tasks"]}
    assert tasks[1]["blocked_by"] == [2] and tasks[1]["notes"][0]["body"] == "Ready"
    assert tasks[1]["time_logs"][0]["duration"] == "1h 30m" and tasks[1]["metadata"]["owner"] == "me"
    run("journal", "hide", "today")
    stream = run("export", "--format", "ndjson", "--journal")
    items = [json.loads(line) for line in stream.splitlines()]
    assert [item["type"] for item in items] == ["task", "task", "journal"]
    assert items[-1]["day"]["entries"]
    for command in ["done 1", "config reset", "batch", "focus start", "delete 1 --force",
                    "skill install --project", "journal add sample", "export --output .todo-app/todo.db"]:
        run("--read-only", *command.split(), success=False)
    assert json.loads(run("--read-only", "list", "--json"))
    run("delete", "2", "--cascade", "--force")
    assert not both("show", "1")["blocked_by"]
    assert json.loads(run("export", "--journal", "--format", "json")) == json.loads(run("export", "--journal", "--format", "json", exe=GO))
    assert run("export", "--journal") == run("export", "--journal", exe=GO)
    run("export", "--journal", "--output", "report.md")
    assert (home / "report.md").read_text().startswith("# Tasks")
    run("recur", "set", "1", "monthly", "--interval", "2")
    preview = json.loads(run("--read-only", "recur", "preview", "1", "--json"))
    assert preview[0]["interval"] == 2 and preview[0]["next_due"] == "2026-05-01"
    assert json.loads(run("export", "--format", "full-json"))["tasks"][0]["recur_interval"] == 2
    run("recur", "set", "1", "monthly", "--interval", "0", success=False)
    run("recur", "set", "1", "daily")
    run("done", "1")
    assert both("show", "3")["due_date"] == "2026-03-02"
    rows = json.loads(run("batch", stdin='{"cmd":"list"}\n{"cmd":"done","args":["999"]}\n'
                          '{"cmd":"journal","args":["New day"]}\ninvalid\n'))
    assert [row["ok"] for row in rows] == [True, False, True, False]
    run("skill", "install", "--project")
    assert (home / ".claude/skills/rondo/SKILL.md").is_file()
    run("skill", "uninstall", "--project")
    for shell in ("bash", "fish", "zsh", "powershell"):
        assert "rondo" in run("completion", shell)
    with sqlite3.connect(data / "todo.db") as db:
        assert not db.execute("PRAGMA foreign_key_check").fetchall()
        assert db.execute("PRAGMA integrity_check").fetchone() == ("ok",)
    assert len(list((data / "backups").glob("backup-*.db"))) == 1
    print("CLI and SQLite compatibility passed")


if __name__ == "__main__":
    with TemporaryDirectory() as path:
        check(Path(path))
