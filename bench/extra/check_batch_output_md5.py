#!/usr/bin/env python3
"""Prove the submission-batch change does not alter the aggregation output: md5(default batch) vs md5(batch=32)."""
import hashlib
import os
import subprocess
from pathlib import Path

PY = "/tmp/bench_v131/.venv/bin/python"
DAG = "/mnt/f/E/hermes-workspace/pipen/bench/bench_pipen_dag.py"
BASE = Path("/tmp/bench_v131/batch_md5")
BASE.mkdir(parents=True, exist_ok=True)
wd = BASE / "wd_b32"
if wd.exists():
    import shutil
    shutil.rmtree(wd)
wd.mkdir()
mk = BASE / "mk_b32.log"
mk.write_text("")
env = dict(os.environ)
env.update({"BENCH_N": "500", "BENCH_FORKS": "32", "BENCH_SLEEP": "0.05", "BENCH_CACHE": "0",
            "BENCH_WORKDIR": str(wd), "BENCH_MARKER": str(mk), "BENCH_PLUGINS": "-runinfo",
            "BENCH_SUBMISSION_BATCH": "32"})
p = subprocess.run([PY, DAG], env=env, cwd=str(wd), capture_output=True, text=True)
print("rc:", p.returncode)
agg32 = wd / "Agg" / "agg.txt"
ref = Path("/tmp/bench_v131/out/artefacts/agg_pipen_s3_n500_r1.txt")


def md5(p_):
    return hashlib.md5(p_.read_bytes()).hexdigest()


print("batch=32 agg.txt md5:", md5(agg32), "bytes:", agg32.stat().st_size)
print("batch=8  agg.txt md5:", md5(ref), "bytes:", ref.stat().st_size)
print("IDENTICAL:", md5(agg32) == md5(ref))
expected = "".join(f"{i}\n" for i in range(500)).encode()
print("matches expected 0..499:", agg32.read_bytes() == expected)
print("marker lines:", sum(1 for _ in mk.open()))
