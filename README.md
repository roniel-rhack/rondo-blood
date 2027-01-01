# RonDO for Blood

RonDO combines a task list, a daily journal and a focus timer in one terminal application. The executable runs Blood code for the TUI, CLI, command handling and storage. Blood's `tui` and `terminal` packages handle layout, widgets, keyboard input, mouse events and terminal restoration. SQLite is linked directly.

## Homebrew

After the first release and [tap](https://github.com/roniel-rhack/homebrew-tap) update, install the native binary on Apple silicon (macOS 15+) or Linux x86-64.

```sh
brew tap roniel-rhack/tap
brew install rondo-blood
rondo-blood
```

The Go command stays at `rondo`. Both clients use the same data directory by default. Substitute `rondo-blood` for `./rondo` in the source examples below. See [release instructions](packaging/README.md) for the supported targets and tap setup.

## Build and run

Tested on Apple silicon with Blood 0.0.30 and the system SQLite library. Use a UTF-8 terminal. Building requires Blood, a native linker and a 64-bit SQLite library with JSON support.

The first fetch populates the package cache and records provenance. The frozen check verifies the cached dependencies without fetching anything.

```sh
blood pkg fetch
blood pkg fetch --frozen
blood build
./rondo
```

By default this opens the same `~/.todo-app/todo.db` and `config.json` as the Go client. Changes made in either client are visible to the other. Use `r` to refresh an open TUI. The application checks the schema on startup and keeps daily SQLite snapshots under `backups/` for 30 days. The TUI proposes a dated filename under `exports/` and asks before replacing an existing file.

To try the application with a separate data directory, run the following in a subshell.

```sh
(
  export RONDO_HOME="$(mktemp -d)"
  ./rondo add "Prepare release" --priority high --due today --tags work,release
  ./rondo subtask add 1 "Run tests"
  ./rondo journal "Started release review"
  ./rondo
)
```

Open an existing database without applying migrations, updating preferences or creating backups with `./rondo --read-only`. Read-only mode requires a compatible schema. You can still create an explicit export. The TUI uses English and automatic terminal colors by default. Use `L` to choose English or Spanish and automatic, light, dark or high-contrast colors. Choices are saved to `appearance.json` alongside the Go-compatible configuration. In read-only mode changes last for the current session only. Launch overrides are available with `./rondo --lang es --theme high-contrast`.

## Terminal guide

The Active tab opens first. It includes pending and in-progress tasks. Use Tab or click a tab to switch between All, Active, Done and Journal. At widths below 74 columns only the focused panel is displayed. The minimum layout is 30 columns by 10 rows.

| Keys | Action |
| --- | --- |
| `:`, `.` | Search commands or open quick actions |
| `+` | Quick add, e.g. `Ship #release !p4 due:tmrw recur:weekly` |
| `f`, `g` | Choose a filter with counts or group the list. A check marks the current choice |
| `z`, `Z` | Fold the current group or expand all. Click a group heading to toggle it |
| `Space`, `v`, `Enter` | Mark individual rows, extend the selection while moving or open bulk actions |
| `E`, `D`, `R` | Edit description, due date or recurrence with next-date preview |
| `B`, `T` | Search and toggle blockers, or inspect the dependency tree |
| `[`, `]` | Move between detail sections |
| `c`, `J`, `K` | Calendar, next or previous journal day |
| `F`, `L` | Focus activity for 35 days or appearance preferences |
| `1`, `2` | Focus the list or details |
| `j`, `k`, arrows | Navigate tasks, subtasks, notes or entries |
| `PgUp`, `PgDn`, mouse wheel | Scroll details or move through a multiline editor |
| `Home`, `End` | Jump to the start or end of the focused panel |
| `<`, `>` | Resize the two panels and remember the ratio |
| `m`, `x` | Maximize or restore the focused panel, or expand a task title |
| `/`, `Esc` | Search as you type, go back or clear a filter |
| `F1`, `F2`, `F3`, `F4` | Sort by creation, due date or priority, or filter by tag |
| `a`, `e`, `d` | Add, edit or delete in the current panel |
| `s`, `t` | Cycle status, toggle the selected subtask or add a subtask with t |
| `n`, `b`, `l` | Open notes, navigate dependencies or log time |
| `a`, `A` in Journal | Write on the selected day or start an entry for today |
| `h`, `H` | Toggle visibility of a journal day or include hidden days |
| `Ctrl+Z` | Undo up to 50 task and journal actions, including bulk edits |
| `p`, `P` | Start or cancel a focus session, or open settings |
| `G`, `X` | Statistics or export options |
| `?`, `q` | Show help or exit |

Forms use Tab and Shift+Tab to move between fields. Left and right change choices. Subtasks, descriptions, notes and journal entries wrap to the available width. Soft line breaks are only visual. In a multiline field, Enter or Ctrl+J inserts a line break. Use Up and Down to move between visible lines and PgUp and PgDn to move by a page. Ctrl+S saves the form. Ctrl+Enter also saves when the terminal sends it as a distinct chord. In a single-line field Enter saves. Use Ctrl+T on date fields to pick a date or type a date directly.

Esc keeps changed task, subtask, note, description, time log, Quick Add and journal drafts in memory. Reopen the corresponding editor to resume. Ctrl+D discards the draft. Drafts expire when the process exits and are only restored when the original form values still match.

 Confirm destructive changes with `y` or cancel with `n`. Removing a task that blocks others requires a second confirmation. Undo history stays on the open connection and is invalidated by changes from another connection. Focus sessions and settings are outside this history.

Quick add previews the parsed title, tags, priority, resolved date and recurrence. It defaults to Medium, like New task. It accepts priorities from `!p1` (low) to `!p4` (urgent), tags, dates such as `due:today`, `due:tmrw`, `due:next-week` and ISO dates, plus daily, weekly, monthly or yearly recurrence. Month and year shifts clamp to the last valid day. Completion uses the current due date, or today if absent. Set intervals from 1 to 999 with `R`. Completing an overdue task advances one interval, so the next task can still be overdue. The TUI asks how to handle unfinished subtasks. Choose the parent alone or include the remaining subtasks. For recurring tasks with a checklist, Space optionally copies the checklist to the next task with all items unchecked. These changes share one undo step.

Live search ranks matches across titles, descriptions, subtasks, notes, tags and metadata. In the journal it searches dates and entries. Press Esc to cancel or clear a search. The calendar uses arrows or hjkl, PgUp/PgDn for months, t for today and Enter to open a day or draft an entry. A dot marks journal days and an exclamation mark marks open deadlines. The footer counts both for the selected date.

Bulk operations cover status, priority, date, adding or removing a tag, and deletion. Press Tab in the actions menu or an action form to review the selection. Deletion lists affected tasks, subtasks, notes and links before confirmation. Blank dates clear the deadline. Each batch is one SQLite transaction and one undo step. Deleting a selection removes the associated dependency links after confirmation.

Use comma-separated tags in the task editor. Blocked by lists prerequisites. Blocks lists tasks that depend on this one. Enter on either field opens a title and ID picker. Use Space to mark tasks, Enter to apply the selection to the form and Ctrl+S to save the task. Esc inside the picker cancels the selection. The standalone B picker applies blockers directly on Enter. Metadata accepts a JSON object of string values. The description and journal support headings, lists, quotes, emphasis, strikethrough, checklists, links and fenced or inline code.

## Command line

Run `./rondo --help` for all commands and flags. Examples below use the selected data directory.

```sh
./rondo list --status pending --tag work --json
./rondo list --search release --fuzzy
./rondo show 1
./rondo edit 1 --meta owner=team --recur weekly --interval 2
./rondo recur preview 1 --json
./rondo note add 1 "Waiting on review"
./rondo timelog add 1 45m --note "Review"
./rondo journal show yesterday
./rondo focus status
./rondo config list
./rondo export --format json --journal --output report.json
./rondo --read-only export --format full-json --journal --output tasks.json
./rondo export --format ndjson
printf '%s\n' '{"cmd":"list"}' '{"cmd":"stats"}' | ./rondo batch
```

`focus start` records a completed session for CLI workflows. Use `p` in the terminal interface for a live countdown. Markdown and JSON exports retain the Go format. Full JSON includes version 1, task details, notes, dependency references, metadata, time logs and recurrence intervals. NDJSON emits one record per task with a type field. Add `--journal` to include visible journal days. Exports omit hidden days, preferences and focus session history. Use SQLite backups for recovery. The CLI also provides completion scripts for Bash, Zsh, Fish and PowerShell and supports `skill install` and `skill uninstall` for Claude Code.

## Verification

GitHub Actions checks pull requests, branch pushes and release tags on macOS and Linux. Manual CI runs also benchmark the two clients on macOS.

- `make test` runs the Blood checker, native tests and linter.
- `make terminal` drives the compiled binary in a disposable pseudo-terminal with a temporary database.
- `make compatibility` compares the Go and Blood clients on a disposable shared database. It expects a Go executable at `../rondo/rondo`. To use another path, run `python3 tests/compatibility.py /path/to/go/rondo`.

The two integration checks require Python 3. The compatibility check compares structured output and export content. It normalizes task ordering on timestamp ties and resolves missing relation details in filtered Go output. Blood retains related task titles and statuses even when a filter hides the other task.

## Performance checks

Run the macOS benchmark with Python 3.11 or later and three release binaries.

```sh
python3 tests/benchmark.py ./rondo /path/to/go-rondo /path/to/rondo-rs
```

The script initializes disposable databases with the same task content, two subtasks and a tag per task. It runs each application in a 120 × 32 pseudo-terminal, warms up once, rotates execution order and reports the median of five runs. It measures time to the first task text, idle resident memory, idle CPU as a percentage of one core, CPU milliseconds during 30 navigation steps and peak resident memory. First-run schema setup, compilation and the terminal emulator are excluded. The Rust client uses its own schema and default sorting order.
