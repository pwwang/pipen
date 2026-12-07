#!/usr/bin/env python3
"""Hash the aggregation output for submission_batch=64, so Table S1d can quote it."""
import hashlib
import os
import shutil
import subprocess
from pathlib import Path

PY = "/tmp/bench_v131/.venv/bin/python"
DAG = "/mnt/f/E/hermes-workspace/pipen/bench/bench_pipen_dag.py"
BASE = Path("/tmp/bench_v131/batch_md5")
wd = BASE / "wd_b64"
shutil.rmtree(wd, ignore_errors=True)
wd.mkdir(parents=True)
mk = BASE / "mk_b64.log"
mk.write_text("")
env = dict(os.environ)
env.update({"BENCH_N": "500", "BENCH_FORKS": "32", "BENCH_SLEEP": "0.05", "BENCH_CACHE": "0",
            "BENCH_WORKDIR": str(wd), "BENCH_MARKER": str(mk), "BENCH_PLUGINS": "-runinfo",
            "BENCH_SUBMISSION_BATCH": "64"})
p = subprocess.run([PY, DAG], env=env, cwd=str(wd), capture_output=True, text=True)
print("rc:", p.returncode, "| markers:", sum(1 for _ in mk.open()))
agg = wd / "DagPipeline-output" / "Agg" / "agg.txt"
ref = Path("/tmp/bench_v131/out/artefacts/agg_pipen_s3_n500_r1.txt")
exp = b"".join(f"{i}\n".encode() for i in range(500))
data = agg.read_bytes()
print("batch=64 md5:", hashlib.md5(data).hexdigest())
print("default  md5:", hashlib.md5(ref.read_bytes()).hexdigest())
print("identical to default:", data == ref.read_bytes(), "| matches 0..499:", data == exp)
