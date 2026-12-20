---
name: check-host-resources
description: Size or stagger heavy tests, builds and experiments on a shared machine. Use before dispatch, launch or retry when worktrees, agents or nested workers could exhaust memory or CPU, or after a suspected resource failure. Skip ordinary lightweight checks.
---

# Keep the shared machine responsive

## Before splitting work

Identify the execution host and any existing queue, allocation or project limit. Count overlapping jobs across projects and worktrees. Include worker pools inside each job, native threads, repeated test fixtures, service containers and peak phases such as linking. A free agent slot says little about available RAM.

Give each owner a share of the same capacity or sequence the heavy phases. Keep analysis, editing and independent review moving. Pass the limit and what releases it through the usual handoff. Direct specialists can adjust their own run within scope.

## Just before running

Check the actual worker environment. On Linux run `python3 -B <skill_dir>/scripts/snapshot.py` for a [read-only snapshot](scripts/snapshot.py). Elsewhere use available runtime metrics. A snapshot reserves nothing. Recheck after a wait or a change in competing work.

- Compare `available_mib` with the tightest visible cgroup headroom, listed from the current group outward. `until_high_mib` measures room before throttling and `until_max_mib` before the hard limit. Use the smaller applicable value. `max` applies at that level only. A null reading, hidden ancestor or empty list leaves limits unknown. Seek equivalent metrics or an explicit job allocation. If you cannot establish room for the heavy step, defer it and continue lighter work.
- `memory_full_pct` shows recent memory stalls over 10 and 60 seconds. Sustained stalls, active swapping or fresh OOM kills are reasons to defer expansion. Old swap use or a cumulative counter alone cannot establish current pressure.
- Leave room for interactive work, other jobs' expected growth and this run's fixed startup costs. Divide the remainder by a representative **peak per worker**, then respect CPU affinity, quotas and other limits. If even one cannot fit, defer or use an authorized smaller batch. If cost is unknown and there is room, start with a bounded serial sample and reassess at peak.

For example, 8 GiB available on the host and 3 GiB left in a shared parent give at most 3 GiB. If startup and reserves need 1 GiB and each worker peaks at 1.5 GiB, only one fits across both pending suites. Start the second after the first releases capacity and recheck.

## Run and recover

Use an existing shared queue when available. Even inside a queue, limit the command and verify the effective worker count. For pytest-xdist, `-n auto` normally follows CPU count. Use `-n N` for a measured cap or `-n 0` for serial diagnosis when allowed. Limit inner pools too. Preserve required coverage, isolation and benchmark conditions. A reduced run cannot certify a required concurrency level.

On a dead worker, exit 137 or timeout, compare `oom_kill` **changes** in the same group and time window with pressure, logs and progress. Parent counters include siblings. Check for a surviving run before retrying. With evidence of overload, let pressure clear and reduce the load. With contrary evidence, investigate the failing tool or test. Avoid identical retry loops, killing other jobs or changing host policy.

Keep routine adjustments internal. Report meaningful limits, incomplete checks and the next safe step in the normal result. Escalate only a decision that needs the user, such as changing a required load target.
