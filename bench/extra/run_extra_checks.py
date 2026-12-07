#!/usr/bin/env python3
"""Run supplementary checks for upgraded pipen 1.3.1 + xqute 2.3.5:
1. Print observed_parallelism and pipeline_run_sec from /tmp/bench_v131/out
2. Measure N=100 forks=1 vs forks=32 (3 reps) on pipen 1.3.1 + xqute 2.3.5
3. Run controlled touch vs content-change test (N=8, 25 jobs) on pipen 1.3.1 + xqute 2.3.5
4. Measure 3 reps of warm caching at N=8 (25 jobs) and N=100 (301 jobs) on pipen 1.3.1 + xqute 2.3.5
5. Run baseline pipen 1.2.3 + xqute 2.2.0 (~/bench/.venv/bin/python) on N=100, N=500, and N=100 caching
   under the SAME idle box loadavg so upgrade vs loadavg is separated cleanly.
"""
import json
import os
import shutil
import statistics
import subprocess
import time
from collections import Counter
from pathlib import Path

V131_PY = "/tmp/bench_v131/.venv/bin/python"
V123_PY = str(Path.home() / "bench/.venv/bin/python")
BENCH_DIR = Path("/mnt/f/E/hermes-workspace/pipen/bench")
DAG_PY = str(BENCH_DIR / "bench_pipen_dag.py")
CACHE_PY = str(BENCH_DIR / "bench_cache_dag.py")
ANALYSE_PY = str(BENCH_DIR / "analyse_marker.py")
EXTRA = Path("/tmp/bench_v131/extra")
shutil.rmtree(EXTRA, ignore_errors=True)
EXTRA.mkdir(parents=True)

def loadavg():
    return open("/proc/loadavg").read().split()[:3]

def run_dag(py, tag, n, forks, cache="0", wd_name=None):
    wd = EXTRA / (wd_name or f"wd_{tag}")
    shutil.rmtree(wd, ignore_errors=True)
    wd.mkdir(parents=True)
    marker = EXTRA / f"marker_{tag}.log"
    marker.write_text("")
    env = dict(os.environ)
    env.update({
        "BENCH_N": str(n), "BENCH_FORKS": str(forks),
        "BENCH_SLEEP": "0.05", "BENCH_CACHE": cache,
        "BENCH_WORKDIR": str(wd), "BENCH_MARKER": str(marker),
        "BENCH_PLUGINS": "-runinfo",
    })
    t0 = time.perf_counter()
    p = subprocess.run([py, DAG_PY], env=env, cwd=str(wd), capture_output=True, text=True)
    wall = round(time.perf_counter() - t0, 3)
    run_sec = None
    for line in p.stdout.splitlines() + p.stderr.splitlines():
        if line.startswith("PIPELINE_RUN_SEC="):
            run_sec = round(float(line.split("=", 1)[1]), 3)
    lines = [l for l in marker.read_text().splitlines() if l.strip()]
    obs = subprocess.run([py, ANALYSE_PY, str(marker)], capture_output=True, text=True).stdout.strip()
    shutil.rmtree(wd, ignore_errors=True)
    return {"tag": tag, "rc": p.returncode, "wall": wall, "run_sec": run_sec,
            "marker_lines": len(lines), "obs": obs}

print("=== 0. Loadavg at start:", loadavg(), "===")

# 1. Inspect existing /tmp/bench_v131/out
d = json.loads(Path("/tmp/bench_v131/out/derived_numbers.json").read_text())
s = json.loads(Path("/tmp/bench_v131/out/summary.json").read_text())
print("\n=== 1. Existing pipen 1.3.1 observed_parallelism (N=100, N=500) ===")
for k, v in d["observed_parallelism"].items():
    if "n100" in k or "n500" in k:
        print(f"  {k}: {v}")
print("  pipen_scaling pipeline_run_sec medians:", s["pipen_scaling"]["pipeline_run_sec_by_n"])

# 2. N=100 forks=1 vs forks=32 (3 reps)
print("\n=== 2. pipen 1.3.1 N=100 forks=1 vs forks=32 (3 reps) ===")
conc100 = {"f1": [], "f32": []}
for rep in (1, 2, 3):
    r1 = run_dag(V131_PY, f"n100_f1_r{rep}", 100, 1)
    r32 = run_dag(V131_PY, f"n100_f32_r{rep}", 100, 32)
    conc100["f1"].append(r1)
    conc100["f32"].append(r32)
    print(f"  rep {rep}: f1={r1['wall']}s (run={r1['run_sec']}s) | f32={r32['wall']}s (run={r32['run_sec']}s)")
med_f1 = statistics.median(x["wall"] for x in conc100["f1"])
med_f32 = statistics.median(x["wall"] for x in conc100["f32"])
print(f"  MEDIAN N=100: forks=1 {med_f1:.3f}s vs forks=32 {med_f32:.3f}s -> speedup={med_f1/med_f32:.2f}x")

# 3. Touch test on pipen 1.3.1
print("\n=== 3. Controlled touch vs content edit (N=8, 25 jobs) on pipen 1.3.1 ===")
t_indir = EXTRA / "touch_indir"
t_indir.mkdir()
for i in range(8):
    (t_indir / f"in{i}.txt").write_text(f"line{i}-v1\n")
t_wd = EXTRA / "touch_wd"
t_marker = EXTRA / "touch_marker.log"
t_marker.write_text("")

def run_cache_phase(py, tag, indir, wd, marker, n=8, mid="A", forks=32):
    off = len(marker.read_text().splitlines())
    env = dict(os.environ)
    env.update({
        "BN_N": str(n), "BN_INDIR": str(indir), "BN_WORKDIR": str(wd),
        "BN_MARKER": str(marker), "BN_MIDVARIANT": mid, "BN_SIDEVARIANT": "A",
        "BN_FORKS": str(forks), "BN_PLUGINS": "-runinfo",
    })
    t0 = time.perf_counter()
    p = subprocess.run([py, CACHE_PY], env=env, cwd=str(EXTRA), capture_output=True, text=True)
    wall = round(time.perf_counter() - t0, 3)
    new = [l.split() for l in marker.read_text().splitlines()[off:] if l.strip()]
    cached_lines = [l.split("core", 1)[-1].strip() for l in p.stdout.splitlines() if "Cached jobs" in l]
    return {"tag": tag, "rc": p.returncode, "wall": wall, "jobs": len(new),
            "by_proc": dict(Counter(l[0] for l in new)), "cached_lines": cached_lines}

touch_res = []
touch_res.append(run_cache_phase(V131_PY, "t0_cold", t_indir, t_wd, t_marker, 8, "B"))
touch_res.append(run_cache_phase(V131_PY, "t1_control_before", t_indir, t_wd, t_marker, 8, "B"))
f4 = t_indir / "in4.txt"
os.utime(f4, None)
touch_res.append(run_cache_phase(V131_PY, "t2_after_touch", t_indir, t_wd, t_marker, 8, "B"))
f4.write_text("line4-v3\n")
touch_res.append(run_cache_phase(V131_PY, "t3_after_content", t_indir, t_wd, t_marker, 8, "B"))
touch_res.append(run_cache_phase(V131_PY, "t4_control_after", t_indir, t_wd, t_marker, 8, "B"))
for r in touch_res:
    print(f"  {r['tag']:<20} rc={r['rc']} wall={r['wall']}s jobs={r['jobs']} {r['by_proc']}")

# 4. Warm caching 3 reps at N=8 (25 jobs) and N=100 (301 jobs)
print("\n=== 4. Warm caching timing 3 reps at N=8 (25 jobs) vs N=100 (301 jobs) ===")
warm_bench = {}
for n in (8, 100):
    indir = EXTRA / f"warm_in_{n}"
    indir.mkdir()
    for i in range(n):
        (indir / f"in{i}.txt").write_text(f"line{i}-v1\n")
    wd = EXTRA / f"warm_wd_{n}"
    mk = EXTRA / f"warm_mk_{n}.log"
    mk.write_text("")
    cold = run_cache_phase(V131_PY, f"n{n}_cold", indir, wd, mk, n=n)
    warms = [run_cache_phase(V131_PY, f"n{n}_warm{r}", indir, wd, mk, n=n) for r in (1, 2, 3)]
    warm_bench[n] = {"cold": cold, "warms": warms,
                     "warm_median": statistics.median(w["wall"] for w in warms)}
    print(f"  N={n} ({3*n+1} jobs): cold={cold['wall']}s (jobs={cold['jobs']}) | "
          f"warms={[w['wall'] for w in warms]} (jobs={[w['jobs'] for w in warms]}) | "
          f"median={warm_bench[n]['warm_median']:.3f}s | ratio={cold['wall']/warm_bench[n]['warm_median']:.2f}x")
    shutil.rmtree(wd, ignore_errors=True)
slope_ms = 1000.0 * (warm_bench[100]["warm_median"] - warm_bench[8]["warm_median"]) / (301 - 25)
fixed_s = warm_bench[8]["warm_median"] - (slope_ms / 1000.0) * 25
print(f"  Two-point warm fit: {fixed_s:.3f}s fixed + {slope_ms:.2f} ms/cached job")

# 5. Same-box control run on pipen 1.2.3 + xqute 2.2.0
print("\n=== 5. Same-box idle control on pipen 1.2.3 + xqute 2.2.0 (loadavg:", loadavg(), ") ===")
ctrl = {}
for n in (100, 500):
    r = run_dag(V123_PY, f"v123_n{n}", n, 32)
    ctrl[f"n{n}"] = r
    print(f"  pipen 1.2.3 N={n}: wall={r['wall']}s (run={r['run_sec']}s) markers={r['marker_lines']}")
c_in = EXTRA / "ctrl_in"
c_in.mkdir()
for i in range(100):
    (c_in / f"in{i}.txt").write_text(f"line{i}-v1\n")
c_wd = EXTRA / "ctrl_wd"
c_mk = EXTRA / "ctrl_mk.log"
c_mk.write_text("")
c_cold = run_cache_phase(V123_PY, "v123_cold", c_in, c_wd, c_mk, n=100)
c_warm = run_cache_phase(V123_PY, "v123_warm", c_in, c_wd, c_mk, n=100)
print(f"  pipen 1.2.3 caching N=100 (301 jobs): cold={c_cold['wall']}s (jobs={c_cold['jobs']}) -> "
      f"warm={c_warm['wall']}s (jobs={c_warm['jobs']}) ({c_cold['wall']/c_warm['wall']:.2f}x)")
shutil.rmtree(c_wd, ignore_errors=True)

summary_out = {
    "conc100": conc100,
    "conc100_median_f1": med_f1,
    "conc100_median_f32": med_f32,
    "conc100_speedup": round(med_f1 / med_f32, 2),
    "touch_test": touch_res,
    "warm_bench": warm_bench,
    "warm_fit_fixed_s": round(fixed_s, 3),
    "warm_fit_ms_per_job": round(slope_ms, 2),
    "v123_idle_control": {"scaling": ctrl, "cache_cold": c_cold, "cache_warm": c_warm},
    "loadavg_end": loadavg(),
}
Path("/tmp/bench_v131/extra_summary.json").write_text(json.dumps(summary_out, indent=2))
print("\n=== DONE, saved /tmp/bench_v131/extra_summary.json ===")
