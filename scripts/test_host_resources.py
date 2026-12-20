"""Exercise the read-only skill with synthetic procfs and cgroup v2 files."""

import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "skills/check-host-resources/scripts/snapshot.py"
MIB = 1024 * 1024


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.proc = Path(folder.name) / "proc"
        self.root = Path(folder.name) / "cgroup"
        self.leaf = self.root / "shared" / "private-job"
        self.leaf.mkdir(parents=True)
        (self.proc / "self").mkdir(parents=True)
        (self.proc / "self/cgroup").write_text("0::/shared/private-job\n")
        (self.root / "cgroup.controllers").write_text("memory cpu")
        self.snapshot = runpy.run_path(str(SCRIPT))["snapshot"]

    def test_keeps_parent_limits_separate_from_host_and_leaf(self):
        (self.proc / "meminfo").write_text("MemAvailable: 8388608 kB\nSwapFree: 0 kB\n")
        (self.proc / "pressure").mkdir()
        (self.proc / "pressure/memory").write_text(
            "some avg10=9.00 avg60=7.00 avg300=5.00 total=900\n"
            "full avg10=8.50 avg60=4.25 avg300=2.00 total=600\n")
        (self.leaf / "memory.max").write_text("max")
        (self.leaf / "cpu.max").write_text("max 100000")
        (self.leaf / "memory.events").write_text("oom 7\noom_kill 2\n")
        parent = self.leaf.parent
        (parent / "memory.current").write_text(str(3 * MIB + 1))
        (parent / "memory.high").write_text(str(3 * MIB))
        (parent / "memory.max").write_text(str(5 * MIB))
        (parent / "cpu.max").write_text("150000 100000")
        data = self.snapshot(self.proc, self.root)
        self.assertEqual(data["available_mib"], 8192)
        self.assertEqual(data["swap_free_mib"], 0)
        self.assertIsNone(data["swap_total_mib"])
        self.assertEqual(data["memory_full_pct"], {"avg10": 8.5, "avg60": 4.25})
        leaf, shared = data["cgroup_v2"]
        self.assertEqual(leaf["until_max_mib"], "max")
        self.assertEqual(leaf["cpu_quota"], "max")
        self.assertEqual(leaf["oom_kill"], 2)
        self.assertIsNone(shared["oom_kill"])
        self.assertEqual(shared["until_high_mib"], 0)
        self.assertEqual(shared["until_max_mib"], 1)
        self.assertEqual(shared["cpu_quota"], 1.5)
        self.assertNotIn("private-job", json.dumps(data))

    def test_visible_mount_root_may_itself_be_limited(self):
        (self.proc / "self/cgroup").write_text("0::/\n")
        (self.root / "memory.current").write_text(str(4 * MIB))
        (self.root / "memory.max").write_text(str(4 * MIB))
        group, = self.snapshot(self.proc, self.root)["cgroup_v2"]
        self.assertEqual(group["until_max_mib"], 0)

    def test_inaccessible_cgroup_keeps_host_readings(self):
        (self.proc / "meminfo").write_text("MemAvailable: 4096 kB\n")
        with patch.object(Path, "is_file", side_effect=PermissionError):
            data = self.snapshot(self.proc, self.root)
        self.assertEqual(data["available_mib"], 4)
        self.assertIsNone(data["cgroup_v2"])

    def test_missing_or_invalid_counters_are_unknown(self):
        (self.proc / "meminfo").write_text("MemAvailable: 8192 MB\n")
        (self.leaf / "memory.max").write_text(str(MIB))
        (self.leaf / "memory.high").write_text("-1")
        (self.leaf / "cpu.max").write_text("100 0")
        data = self.snapshot(self.proc, self.root)
        self.assertIsNone(data["available_mib"])
        self.assertIsNone(data["memory_full_pct"])
        self.assertTrue(all(value is None for value in data["cgroup_v2"][0].values()))
        for bad in ("1:memory:/shared", "0::/../shared", "0::/missing"):
            with self.subTest(membership=bad):
                (self.proc / "self/cgroup").write_text(bad)
                self.assertIsNone(self.snapshot(self.proc, self.root)["cgroup_v2"])

    def test_cli_emits_a_single_json_snapshot(self):
        result = subprocess.run([sys.executable, "-B", str(SCRIPT)], check=True,
                                capture_output=True, text=True)
        self.assertEqual(set(json.loads(result.stdout)), {
            "available_mib", "swap_free_mib", "swap_total_mib", "memory_full_pct",
            "affinity_cpus", "cgroup_v2",
        })
