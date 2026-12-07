#!/usr/bin/env python3
"""Submission-batch experiment on pipen 1.3.1: N=500, forks=32, batch in {default, 32, 64}, 3 reps.

Records wall, PIPELINE_RUN_SEC, marker-derived concurrency for each rep.
"""
import json
import os
import shutil
import statistics
import subprocess
import time
from pathlib import Path

PY = "/tmp/bench_v131/.venv/bin/python"
DAG = "/mnt/f/E/hermes-workspace/pipen/bench/bench_pipen_dag.py"
AN = "/mnt/f/E/hermes-workspace/pipen/bench/analyse_marker.py"
BASE = Path("/tmp/bench_v131/batch")
shutil.rmtree(BASE, ignore_errors=True)
BASE.mkdir(parents=True)


def run(batch, rep):
    tag = f"b{batch or 'def'}_r{rep}"
    wd = BASE / f"wd_{tag}"
    wd.mkdir()
    marker = BASE / f"mk_{tag}.log"
    marker.write_text("")
    env = dict(os.environ)
    env.update({
        "BENCH_N": "500", "BENCH_FORKS": "32", "BENCH_SLEEP": "0.05",
        "BENCH_CACHE": "0", "BENCH_WORKDIR": str(wd), "BENCH_MARKER": str(marker),
        "BENCH_PLUGINS": "-runinfo",
    })
    if batch:
        env["BENCH_SUBMISSION_BATCH"] = str(batch)
    t0 = time.perf_counter()
    p = subprocess.run([PY, DAG], env=env, cwd=str(wd), capture_output=True, text=True)
    wall = round(time.perf_counter() - t0, 3)
    runsec = None
    for line in p.stdout.splitlines():
        if line.startswith("PIPELINE_RUN_SEC="):
            runsec = round(float(line.split("=", 1)[1]), 3)
    obs = subprocess.run([PY, AN, str(marker)], capture_output=True, text=True).stdout
    peak = mean = None
    for line in obs.splitlines():
        if line.startswith("peak_concurrent_jobs="):
            peak = int(line.split("=")[1])
        if line.startswith("mean_concurrent_jobs="):
            mean = float(line.split("=")[1])
    n_lines = sum(1 for _ in marker.open())
    agg_ok = (wd / "Agg" / "agg.txt").exists()
    agg_bytes = (wd / "Agg" / "agg.txt").stat().st_size if agg_ok else None
    shutil.rmtree(wd, ignore_errors=True)
    return {"batch": batch or "default(8)", "rep": rep, "rc": p.returncode, "wall": wall,
            "run_sec": runsec, "marker_lines": n_lines, "peak_concurrent": peak,
            "mean_concurrent": mean, "agg_exists": agg_ok, "agg_bytes": agg_bytes}


recs = []
for batch in (None, 32, 64):
    for rep in (1, 2, 3):
        r = run(batch, rep)
        recs.append(r)
        print(f"  batch={r['batch']:<11} rep{rep} rc={r['rc']} wall={r['wall']:>6.3f}s run={r['run_sec']} "
              f"peak={r['peak_concurrent']} mean={r['mean_concurrent']} markers={r['marker_lines']}")

print("\n=== medians ===")
summary = {}
for batch in ("default(8)", "32", "64"):
    ws = [r["wall"] for r in recs if str(r["batch"]) == batch]
    summary[batch] = {"wall_median": round(statistics.median(ws), 3),
                      "wall_all": ws,
                      "peak": [r["peak_concurrent"] for r in recs if str(r["batch"]) == batch],
                      "mean_concurrent": [r["mean_concurrent"] for r in recs if str(r["batch"]) == batch]}
    print(f"  {batch:<11} median={summary[batch]['wall_median']:>6.3f}s  reps={ws}")
Path("/tmp/bench_v131/batch_summary.json").write_text(json.dumps(
    {"records": recs, "summary": summary}, indent=2))
print("\nsaved /tmp/bench_v131/batch_summary.json")
