#!/usr/bin/env python3
"""Same-box control: pipen 1.2.3 + xqute 2.2.0, 3 reps at N=100 and N=500, plus caching cold/warm."""
import json
import os
import shutil
import statistics
import subprocess
import time
from pathlib import Path

PY = "/home/pwwang/bench/.venv/bin/python"
DAG = "/mnt/f/E/hermes-workspace/pipen/bench/bench_pipen_dag.py"
CACHE = "/mnt/f/E/hermes-workspace/pipen/bench/bench_cache_dag.py"
AN = "/mnt/f/E/hermes-workspace/pipen/bench/analyse_marker.py"
BASE = Path("/tmp/bench_v131/control123")
shutil.rmtree(BASE, ignore_errors=True)
BASE.mkdir(parents=True)


def loadavg():
    return open("/proc/loadavg").read().split()[:3]


def dag(n, rep):
    tag = f"v123_n{n}_r{rep}"
    wd = BASE / f"wd_{tag}"
    wd.mkdir(parents=True)
    mk = BASE / f"mk_{tag}.log"
    mk.write_text("")
    env = dict(os.environ)
    env.update({"BENCH_N": str(n), "BENCH_FORKS": "32", "BENCH_SLEEP": "0.05",
                "BENCH_CACHE": "0", "BENCH_WORKDIR": str(wd), "BENCH_MARKER": str(mk),
                "BENCH_PLUGINS": "-runinfo"})
    t0 = time.perf_counter()
    p = subprocess.run([PY, DAG], env=env, cwd=str(wd), capture_output=True, text=True)
    wall = round(time.perf_counter() - t0, 3)
    obs = subprocess.run([PY, AN, str(mk)], capture_output=True, text=True).stdout
    peak = next((int(l.split("=")[1]) for l in obs.splitlines() if l.startswith("peak_concurrent_jobs=")), None)
    mean = next((float(l.split("=")[1]) for l in obs.splitlines() if l.startswith("mean_concurrent_jobs=")), None)
    lines = sum(1 for _ in mk.open())
    shutil.rmtree(wd, ignore_errors=True)
    return {"n": n, "rep": rep, "rc": p.returncode, "wall": wall, "marker_lines": lines,
            "peak": peak, "mean": mean, "loadavg": loadavg()}


recs = []
for n in (100, 500):
    for rep in (1, 2, 3):
        r = dag(n, rep)
        recs.append(r)
        print(f"  1.2.3 N={n} rep{rep} rc={r['rc']} wall={r['wall']:>7.3f}s markers={r['marker_lines']} "
              f"peak={r['peak']} mean={r['mean']} loadavg={r['loadavg']}")

print("\n=== 1.2.3 medians ===")
summary = {}
for n in (100, 500):
    ws = [r["wall"] for r in recs if r["n"] == n]
    summary[n] = {"wall_median": round(statistics.median(ws), 3), "all": ws}
    print(f"  N={n}: median={summary[n]['wall_median']}s reps={ws}")

# caching cold/warm on 1.2.3
print("\n=== 1.2.3 caching (301 jobs) ===")
indir = BASE / "cache_in"
indir.mkdir()
for i in range(100):
    (indir / f"in{i}.txt").write_text(f"line{i}-v1\n")
wd = BASE / "cache_wd"
mk = BASE / "cache_mk.log"
mk.write_text("")


def cache_phase(tag):
    off = sum(1 for _ in mk.open())
    env = dict(os.environ)
    env.update({"BN_N": "100", "BN_INDIR": str(indir), "BN_WORKDIR": str(wd),
                "BN_MARKER": str(mk), "BN_MIDVARIANT": "A", "BN_SIDEVARIANT": "A",
                "BN_FORKS": "32", "BN_PLUGINS": "-runinfo"})
    t0 = time.perf_counter()
    p = subprocess.run([PY, CACHE], env=env, cwd=str(BASE), capture_output=True, text=True)
    wall = round(time.perf_counter() - t0, 3)
    new = [l for l in mk.read_text().splitlines()[off:] if l.strip()]
    return {"tag": tag, "rc": p.returncode, "wall": wall, "jobs": len(new)}


cold = cache_phase("cold")
warm1 = cache_phase("warm1")
warm2 = cache_phase("warm2")
print(f"  cold={cold['wall']}s (jobs={cold['jobs']}) warm1={warm1['wall']}s (jobs={warm1['jobs']}) "
      f"warm2={warm2['wall']}s (jobs={warm2['jobs']}) speedup={cold['wall'] / warm1['wall']:.2f}x")
shutil.rmtree(wd, ignore_errors=True)

Path("/tmp/bench_v131/control_123.json").write_text(json.dumps(
    {"scaling": recs, "scaling_summary": summary,
     "caching": {"cold": cold, "warm1": warm1, "warm2": warm2},
     "loadavg_end": loadavg()}, indent=2))
print("\nsaved /tmp/bench_v131/control_123.json")
