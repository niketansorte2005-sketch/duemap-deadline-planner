# Design and limits

The data layer is a single local SQLite table, with primary keys and numerical checks. Input validation happens before insertion. Timed deadlines normalize to UTC; date-only deadlines retain their local date and IANA zone. This prevents differences in offset representation from making repeat imports conflict. Identical task details do not reset completion. Conflicting or invalid CSV files are rejected in full; edits and state transitions are explicit.

## Scheduling as a constrained allocation

1. Construct each day's work window using the chosen timezone. Convert start/end to UTC and remove elapsed minutes from today's capacity. Skip weekends if requested.
2. Treat a timed task's instant as its cutoff. For date-only tasks, the beginning of the local date is a conservative *planning* cutoff, not an assertion that the submission closes then. On that date mark verify today; after the date passes mark overdue.
3. Exclude unknown, overdue and completed tasks from automatic allocation. Surface their action separately.
4. Sort eligible tasks by conservative cutoff, then priority, then ID. Walk the daily windows in order, taking the minimum of remaining task minutes, available window minutes, and time before cutoff. Advance the slot cursor, thereby preventing overlapping work.
5. If work remains, distinguish a cutoff within the planning horizon (risk) from a cutoff later than the horizon (more time may be available).

This greedy earliest-cutoff allocation is appropriate for divisible independent work estimates available now. It does not model dependencies, different daily windows, fixed appointments, buffer time, interruption cost, sleep, or progress already made unless the user edits estimates. Capacity risk means the configured work windows are insufficient under this policy, not that a task is impossible.

## Time handling

Comparisons and durations use UTC. Named-zone wall time uses a round-trip validity check: a nonexistent local session start on a spring-forward day is skipped with a warning; a repeated start in autumn chooses the earlier real instant. Session duration is elapsed minutes and ends no later than the next local midnight. Windows that theoretically cross midnight are invalid input. In the rare case that a date boundary itself does not exist, the invalid cutoff is rejected or the session skipped; the user should choose valid dates/windows. Timed input must explicitly include an offset to avoid DST ambiguity. A date-only cutoff is evaluated in the date's own timezone, even when the planner uses another timezone.

## Report integrity and verification

HTML task strings are escaped, not inserted as markup. The SVG shows minutes, not completion percentages. Data is generated from the same Plan object used for the schedule; no duplicated calculation in the chart. The Python tests include 30 deterministic randomized schedules validating nonoverlap, conservation of estimates, cutoff compliance and capacity limits. The demo is a generic synthetic workload, and automated tests do not establish student performance improvements.
