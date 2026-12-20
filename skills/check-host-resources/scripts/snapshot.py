"""Read Linux memory pressure and visible cgroup v2 limits without reserving capacity."""

import json
import os
from pathlib import Path
import re


def read(path):
    try:
        return path.read_text(encoding="ascii").strip()
    except (OSError, UnicodeError):
        return ""


def full_pressure(path):
    match = re.search(r"^full avg10=(\d+\.\d+) avg60=(\d+\.\d+)\b", read(path), re.M)
    if match:
        return {"avg10": float(match[1]), "avg60": float(match[2])}


def group_stats(group):
    current = read(group / "memory.current")

    def remaining(name):
        limit = read(group / name)
        if limit == "max":
            return "max"
        if current.isdecimal() and limit.isdecimal():
            return max(0, int(limit) - int(current)) // (1024 * 1024)

    quota = None
    cpu = re.fullmatch(r"(max|\d+) (\d+)", read(group / "cpu.max"))
    if cpu and int(cpu[2]) > 0:
        quota = "max" if cpu[1] == "max" else int(cpu[1]) / int(cpu[2])
    killed = re.search(r"^oom_kill (\d+)$", read(group / "memory.events"), re.M)
    return {
        "until_high_mib": remaining("memory.high"),
        "until_max_mib": remaining("memory.max"),
        "cpu_quota": quota,
        "memory_full_pct": full_pressure(group / "memory.pressure"),
        "oom_kill": int(killed[1]) if killed else None,
    }


def visible_groups(proc, root):
    member = re.search(r"^0::/([^\n]*)$", read(proc / "self/cgroup"), re.M)
    if not member or not (root / "cgroup.controllers").is_file():
        return None
    relative = Path(member[1])
    if relative.is_absolute() or ".." in relative.parts:
        return None
    group = root / relative
    if not group.is_dir():
        return None
    groups = []
    while group != root:
        groups.append(group_stats(group))
        group = group.parent
    # A container may see a limited subtree mounted as its root.
    if (root / "memory.current").is_file() or (root / "cpu.max").is_file():
        groups.append(group_stats(root))
    return groups


def snapshot(proc=Path("/proc"), root=Path("/sys/fs/cgroup")):
    info = read(proc / "meminfo")

    def mib(label):
        match = re.search(rf"^{label}:\s+(\d+) kB$", info, re.M)
        return int(match[1]) // 1024 if match else None

    try:
        cpus = len(os.sched_getaffinity(0))
    except (AttributeError, OSError):
        cpus = None
    try:
        groups = visible_groups(proc, root)
    except OSError:
        groups = None
    return {
        "available_mib": mib("MemAvailable"),
        "swap_free_mib": mib("SwapFree"),
        "swap_total_mib": mib("SwapTotal"),
        "memory_full_pct": full_pressure(proc / "pressure/memory"),
        "affinity_cpus": cpus,
        "cgroup_v2": groups,
    }


if __name__ == "__main__":
    print(json.dumps(snapshot(), indent=2))
