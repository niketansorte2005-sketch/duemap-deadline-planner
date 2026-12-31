# Daily workflow

1. Record tasks as soon as you're aware of them. Set an estimate for **remaining** minutes.
2. Enter an exact time only when the source gives it. Otherwise choose date or unknown.
3. Generate the plan with the time windows available before your deadlines.
4. Review flagged tasks. If an estimate won't fit, adjust the work window, renegotiate the deadline, or reduce scope. Confirm uncertain dates with the actual source.
5. After completing or working on a task, mark it done or edit its estimate and regenerate.

## Adding tasks

All commands below work in the repo root. Choose a database path for your own records.

```sh
python3 -m duemap --db study.sqlite3 add report --title "Lab report" --category College --kind date --due 2027-02-08 --zone Asia/Kolkata --minutes 120
python3 -m duemap --db study.sqlite3 add exam --title "Online test" --category Study --kind timed --due 2027-02-08T19:00:00+05:30 --minutes 60 --priority 1
python3 -m duemap --db study.sqlite3 add internship --title "Check opening date" --category Career --kind unknown --minutes 20 --priority 1
python3 -m duemap --db study.sqlite3 list --tz Asia/Kolkata
```

A timed deadline requires its UTC offset (e.g. +05:30) and omits --zone. A date-only deadline must specify IANA timezone in --zone; an unknown deadline must omit both. The date itself is not given a fictitious time.

## CSV format

```csv
id,title,category,kind,due,zone,minutes,priority
report,Lab report,College,date,2027-02-08,Asia/Kolkata,120,2
exam,Online test,Study,timed,2027-02-08T19:00:00+05:30,,60,1
internship,Check opening date,Career,unknown,,,20,1
```

Required fields are listed exactly in that order. ID permits 1–40 ASCII letters, numbers, hyphens and underscores. Titles/categories are capped at 120/50 characters. Minutes: 1–10,080; priority 1 (highest) to 3 (lowest). Existing matching rows remain unchanged, even if marked complete. A conflicting ID rejects the full import so you won't accidentally overwrite data. Use edit to replace the details intentionally.

## Replan and progress

```sh
python3 -m duemap --db study.sqlite3 plan --days 7 --tz Asia/Kolkata --start 18:00 --daily-minutes 120 --skip-weekends --out output
python3 -m duemap --db study.sqlite3 edit report --title "Lab report" --category College --kind date --due 2027-02-08 --zone Asia/Kolkata --minutes 45
python3 -m duemap --db study.sqlite3 done report
python3 -m duemap --db study.sqlite3 reopen report
```

Plan starts on the current local date; use --now with a complete ISO datetime to reproduce a past or hypothetical plan. A single session per day is supported, 1–720 minutes, 1–31 planning days; it cannot cross local midnight. Open output/plan.html; export includes the same data as plan.json and a compact plan.svg.

Keep your personal SQLite file and generated task reports private. They are not uploaded or encrypted by this program. If migrating to another machine, close the CLI and copy the database safely. Never replace your live database with the sample.
