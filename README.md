# DueMap — Deadline & Study Planner

[![Tests](https://github.com/niketansorte2005-sketch/duemap-deadline-planner/actions/workflows/ci.yml/badge.svg)](https://github.com/niketansorte2005-sketch/duemap-deadline-planner/actions/workflows/ci.yml)

A college student may have three assignments due this week, an exam with a known time, and an application whose deadline has not been announced. A normal to-do list treats every item similarly. DueMap keeps each kind of deadline separate and builds an offline daily work plan from the time the student actually has.

![Dashboard from eight generic example tasks, not personal data](docs/demo/plan.svg)

The example uses five 90-minute evening windows, totaling 450 minutes. Two tasks cannot fit before their deadlines, two need date/cutoff confirmation and one is already overdue. These are diagnostic flags, not invented deadlines. [Demo JSON](docs/demo/plan.json) · [Open local dashboard source](docs/demo/plan.html) · [Passed CI run](https://github.com/niketansorte2005-sketch/duemap-deadline-planner/actions/runs/52932552836).

## What it does

- Tracks tasks in SQLite with an estimate, category, importance and completion state.
- Accepts an exact timestamp with UTC offset, a date with unknown time and named timezone, or an unannounced date.
- Imports a CSV atomically; repeat imports are harmless, conflicting IDs are rejected.
- Plans earliest deadlines first inside a chosen daily work window, breaking ties by priority.
- Marks shortfalls before the deadline, overdue work, and cutoffs that need confirmation.
- Exports an accessible, standalone HTML plan, SVG capacity chart and JSON report. Nothing leaves your machine.
- Allows editing, completing and reopening tasks so tomorrow's plan reflects your actual remaining work.

## How to try it

**Requirements:** Python 3.10+ with IANA timezone data (Linux, macOS or WSL recommended). No web server, account, API key or Python package installation needed.

```sh
python3 tools/demo.py
```

Open `output/demo/plan.html` in your browser. This imports the included synthetic CSV into an isolated temporary database, generates the dashboard and removes the temporary database afterward. It does not touch your personal database.

### Use it for your own tasks

```sh
python3 -m duemap --db my-tasks.sqlite3 import examples/tasks.csv
python3 -m duemap --db my-tasks.sqlite3 add worksheet --title "Finish worksheet" --category College --kind timed --due 2027-02-05T20:00:00+05:30 --minutes 45 --priority 1
python3 -m duemap --db my-tasks.sqlite3 list
python3 -m duemap --db my-tasks.sqlite3 plan --start 18:00 --daily-minutes 90 --skip-weekends
```

Open `output/plan.html`. To record progress, edit the estimate to the remaining minutes, or mark the task finished:

```sh
python3 -m duemap --db my-tasks.sqlite3 done worksheet
python3 -m duemap --db my-tasks.sqlite3 reopen worksheet
```

Use `edit` with the same arguments as `add` to change a task. It preserves completion state. See `python3 -m duemap --help` or [the user workflow](docs/usage.md) for examples of all deadline kinds.

## Planning policy

| Deadline kind | Behavior |
|---|---|
| Timed | Allocate work before the exact instant; compare across timezones in UTC. |
| Date only | Aim to finish before that date begins in its stated timezone, as a conservative plan. On the date, ask for cutoff confirmation, not a made-up time. |
| Unknown | Surface a confirmation action; do not silently assign a due date. |
| Overdue / done | Flag overdue tasks for review; exclude completed tasks from the workload. |

Plan windows use the selected timezone, today's remaining available time, a daily capacity and optional weekend exclusion. DueMap assigns work in earliest-cutoff order; priority 1 is highest and breaks equal-cutoff ties. It will not allocate work past a cutoff or assume time outside the selected windows. A remaining estimate is **capacity risk** when the deadline falls within the horizon, or **beyond horizon** when more planning days remain. The estimate of time required comes from the user; this is a planner, not a guarantee or calendar meeting scheduler.

## Architecture

```text
CSV file / CLI task edits
          |
     task validation ── SQLite storage
                         |
                 open tasks + work windows
                         |
                  earliest-cutoff planner
                         |
                session and exception list
                    /       |        \
                  HTML      SVG      JSON
```

Unit tests exercise each layer, while the integration tests run the actual command-line workflow. [Design notes](docs/design.md) explain the time model, transaction behavior and allocation logic.

## Tested example

The fixed synthetic week starts February 1, 2027 at 17:30 IST. Its first lab preparation task needs 90 minutes but there are only 60 minutes between the 18:00 work-window start and 19:00 deadline. The planner therefore schedules 60 minutes and flags the remaining 30. An elective reflection due February 3 has an unconfirmed time; it is planned to finish before that date, rather than pretending the deadline is 23:59.

| Output | Verified result |
|---|---:|
| Tasks imported | 8 |
| Planned / available | 450 / 450 minutes |
| Capacity risks | 2 |
| Cutoffs needing confirmation | 2 |
| Overdue tasks | 1 |

Run automated tests and reproduce the checked-in demonstration:

```sh
python3 -m unittest discover -s tests -v
python3 tools/demo.py --out build/demo
```

**29 tests passed locally**, including exact cutoff boundaries, DST gaps and repeated times, timezone conversion, randomized plan invariants, CSV rollback, idempotent import, private storage, escaping and CLI-to-dashboard integration.

## Applications and future scope

Useful for students preparing for several deadlines and people juggling evening study or side projects. For more complex schedules, the next iteration could support multiple daily windows, manually locked sessions, dependencies, progress timed per task, and optional calendar integration. DueMap does not send notifications, synchronize devices or infer deadlines from private messages. The generated HTML may contain sensitive task titles: keep your own reports and databases local.

Original AI-assisted portfolio implementation, MIT licensed. The examples use generic synthetic data; personal task management outcomes are not claimed.
