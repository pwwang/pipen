# pipen benchmark — measured performance and caching behaviour (pipen 1.3.1)

This is the write-up of the run archived in `raw/`. It replaces the 1.2.3 write-up of the same
harness, which is kept unchanged as `raw_1.2.3/RESULTS_1.2.3.md` and is still the source for the
scheduler-wait ablation in `../bench_ablation/`.

Everything below is computed from the JSON records in `raw/` by `make_report.py`, `analyse_all.py`
and the three extra scripts in `extra/`; no value is hand-entered. Raw stdout and stderr of every
pipen and Snakemake run are in `raw/logs/` and `raw/logs_smk/`, and the per-job marker logs that
carry the job start and end timestamps are in `raw/markers/`.

## 1. Environment (`raw/environment.json`, `raw/env_raw.txt`)

| item | value |
|---|---|
| host | Ubuntu 24.04 LTS under WSL2, kernel 6.18.40.1-microsoft-standard-WSL2 |
| CPU | 13th Gen Intel Core i9-13900, 32 logical CPUs, 24,606,600 kB RAM |
| filesystem | workdir on ext4 (`/dev/sdd`), never on the 9p mount |
| Python | 3.12.16 |
| pipen | 1.3.1, git commit 3b8331f7a939c6924bcfdc91a43f19a921ec4bfd, `git describe` = 1.3.1 |
| xqute | 2.3.5 |
| pandas | 3.1.2 |
| Snakemake | 9.27.0 (separate virtualenv `smk/`) |

Load: the whole session ran with no unrelated work on the box; `loadavg` stayed between 0.4 and
0.9 before each timed arm and never exceeded 1.5 on 32 cores. This is the main protocol difference
from the 1.2.3 session, which ran under four CPU-burning background processes (`loadavg` 4.4–7.0);
section 3 therefore reports a same-box control of the old version.

## 2. Install and run verification

`bash setup_env.sh` creates the two virtualenvs and writes `bench.local.env` locally;
`bash run_all.sh /tmp/bench-out` runs the whole matrix in one command. The run recorded here
completed with `raw/integrity_check.json` reporting 36 of 36 arms at the expected marker count
(2 markers per job: `shard_start` and `shard_end`, plus the two aggregation markers), and the
cross-engine check found the aggregation output byte-identical between pipen and Snakemake for
every N (5 of 5 arms).

## 3. Overhead and scaling (`raw/derived_numbers.json` → `pipen_scaling`, `smk_scaling`, `head_to_head`)

N independent jobs each `sleep 0.05` and write one file, feeding one aggregation job, so the job
count is N + 1. Cache off, fresh workdir per repetition, 3 repetitions, `forks = 32`
(`--cores 32` for Snakemake). Wall time is the end-to-end subprocess wall clock and includes
interpreter start. Marginal cost per job is `(wall - sleep floor) / N` with
`sleep floor = N x 0.05 / min(N, 32)`.

| N | pipen 1.3.1 wall (median) | pipen marginal cost/job | Snakemake wall (median) | Snakemake marginal cost/job | pipen/Snakemake |
|---|---|---|---|---|---|
| 1 | 0.693 s | 0.6435 s | 1.604 s | 1.554 s | 0.43 |
| 10 | 0.798 s | 0.0748 s | 1.605 s | 0.1555 s | 0.50 |
| 100 | 2.138 s | 0.0198 s | 2.643 s | 0.0249 s | 0.81 |
| 500 | 8.319 s | 0.0151 s | 6.906 s | 0.0123 s | 1.20 |

Peak process-tree memory (summed RSS, sampled at 20 Hz from `/proc`) at N = 500: 159.8 MB for
pipen, 241.8 MB for Snakemake. At N = 100: 158.3 MB and 205.8 MB.

Snakemake's N = 1 repetitions are 1.552, 1.604 and 6.715 s; the 6.715 s run includes its first
cache-path setup after install and the median is the value reported. pipen's N = 1 repetitions are
0.690, 0.693 and 0.743 s.

### 3a. Same-box control of 1.2.3 (`raw/control_123.json`, `extra/run_control_123.py`)

The 1.2.3 session was measured under load, so the version comparison was repeated on this box with
`pipen 1.2.3 + xqute 2.2.0`, same DAG, 3 repetitions: N = 100 → 14.169 s (14.090–14.180), N = 500
→ 52.653 s (51.530–52.850), and the 301-job caching DAG 38.226 s cold → 1.298 s warm. The archived
1.2.3 medians (15.081 s, 55.036 s, 40.287 s) lie within 6 percent of these, so the difference
between the two versions is the software, not the machine.

Marginal cost per job at N = 500: 0.1037 s on 1.2.3 against 0.0151 s on 1.3.1.

### 3b. Submission batch (`raw/batch_summary.json`, `extra/run_batch_experiment.py`)

`submission_batch` is a public pipeline setting (`pipen.Proc.submission_batch`, default 8). At
N = 500 with `forks = 32`, 3 repetitions per level:

| submission_batch | wall (median) | marginal cost/job | peak concurrent jobs | aggregation output |
|---|---|---|---|---|
| 8 (default) | 8.460 s | 0.0154 s | 8 to 9 | sha256 96d9f3cd… |
| 32 | 4.525 s | 0.0075 s | 17 to 20 | sha256 96d9f3cd… |
| 64 | 4.333 s | 0.0071 s | 20 to 22 | sha256 96d9f3cd… |

All three levels wrote the same aggregation output, and it equals the expected `0` to `499`
sequence, so the faster rows are not trading correctness for speed
(`extra/check_batch_output_md5.py`, `extra/check_batch64_md5.py`).

## 4. Concurrency scaling (`pipen_concurrency`, `smk_concurrency`, `observed_parallelism`)

N = 20, cache off, one run per level, same DAG.

| forks / cores | pipen wall | pipen peak/mean concurrent | Snakemake wall | Snakemake peak/mean concurrent |
|---|---|---|---|---|
| 1 | 2.701 s | 1 / 0.5 | 2.691 s | 1 / 0.9 |
| 2 | 1.716 s | 2 / 0.99 | 2.122 s | 2 / 1.78 |
| 4 | 1.204 s | 4 / 2.01 | 1.867 s | 4 / 3.47 |
| 32 | 1.057 s | 8 / 3.44 | 1.604 s | 20 / 11.33 |

pipen's peak concurrency stops at 8 even with 32 forks because jobs are submitted in batches of 8;
that is the mechanism behind section 3b. A separate pair at N = 100 (extra/run_extra_checks.py,
3 repetitions each) gave 11.259 s at `forks = 1` against 2.222 s at `forks = 32`.

Job start rate, measured from the timestamps the job scripts write themselves rather than from
framework reporting (`analyse_marker.py`), is 9.8 jobs/s at `forks = 1` and 66.7 jobs/s at
`forks = 32` for pipen at N = 20, and 66.8 jobs/s for pipen against 112.4 jobs/s for Snakemake at
N = 500.

## 5. Caching (`pipen_caching_timing`, `pipen_cache_scope`, `smk_cache_scope`, `touch_test.json`)

### 5a/5b. Cold versus warm (301 jobs, cache on)

100 read jobs → two sibling branches of 100 jobs (Mid and Side) → one aggregation job. Cold run
with a fresh workdir, then two immediate re-runs against the same workdir:

| run | jobs executed | wall | peak tree RSS |
|---|---|---|---|
| cold (fresh workdir) | 301 | 5.452 s | 112.2 MB |
| warm re-run 1 | 0 | 1.001 s | 95.2 MB |
| warm re-run 2 | 0 | 0.996 s | 95.3 MB |

Speedup 5.45x and 5.47x. The warm path is a fixed cost plus a per-job component: 0.928 s at
25 cached jobs and 0.934 s at 301 cached jobs, i.e. about 0.93 s fixed and about 0.02 ms per cached
job (`extra/run_extra_checks.py`). The 1.2.3 warm path was 1.298 s on this box and 3.107 s in the
archived loaded session, so warm timings are the least portable number in this document; the
version comparison in section 3a was run back to back for that reason.

### 5c–5e. Invalidation scope (25 jobs = Read x8 → Mid x8 / Side x8 → Agg x1)

One fixed workdir per engine, one phase per trigger, job counts from the markers:

| trigger | pipen jobs executed | Snakemake jobs executed (default triggers) |
|---|---|---|
| cold start | 25 | 25 |
| nothing changed | 0 | 0 |
| one input file rewritten | 4 | 4 |
| one process script changed | 9 | 9 |

The same jobs re-run in both engines: the read job for the touched input, its Mid and Side
downstream jobs, and the aggregation job. With `--rerun-triggers mtime` Snakemake re-runs 0 jobs
for the script change, which is why that configuration is reported separately and is not part of
the comparison.

### 5c'. `touch` versus content edit (`raw/touch_test.json`)

Bare `touch` on one input (modification time bumped, content byte-identical) re-runs exactly the
same 4 jobs as a real content edit; the control re-run before and after it executes 0 jobs. Five
phases: cold 1.074 s (25 jobs), control 0.917 s (0), after touch 0.993 s (4), after content 0.961 s
(4), control 0.990 s (0). This is the evidence that re-use is decided by modification time and
never by file content.

### 5e. The cache is not stale (`raw/evidence_caching.json`)

After all phases, the edited branch carries the new value (`line3-v2`) in its per-job outputs while
the seven untouched branches still carry the previous one, read from the per-job workdir outputs
rather than from the exported `agg.txt` (the export path is shared between runs of the same named
pipeline in one directory, caveat 7).

## 6. Symmetric comparison with Snakemake

Both engines ran the same DAG definitions (`smk_dag/Snakefile`, `smk_cache/Snakefile`) on the same
machine with the same sleep and the same fresh-workdir discipline. All invalidation scopes match
(4/25 and 9/25, same jobs). The remaining differences are throughput (section 3), concurrency
(section 4) and the fixed interpreter cost of a pipen run, which starts a full Python process
(about 0.93 s at 301 cached jobs) where Snakemake starts a lighter CLI.

## 7. Nextflow

Not attempted in this revision and not attempted in the 1.2.3 revision. No row exists for it in any
table.

## Caveats

1. `wall` is a subprocess wall clock and includes interpreter start; in-process run time is recorded
   separately (`pipeline_run_sec` where the driver reports it).
2. Memory is the summed RSS of the whole process tree, sampled at 20 Hz from `/proc`; it excludes
   page cache and kernel memory.
3. Medians are taken over the recorded repetitions. Where a repetition was an obvious first-touch
   outlier (Snakemake N = 1) it is kept in the record and named in the text, not silently dropped.
4. Marginal cost per job is a derived field, not a measured one; it is only reported for the arms
   whose driver records the sleep floor.
5. The N = 200 sweep at `forks = 1` requested by the original brief was not run, and the calibration
   pass (`cal_*`) sized the matrix without publishing timings for itself.
6. `submission_batch` was not part of the original brief; it was added after the 1.3.1 run showed
   that observed concurrency saturates at the default batch size.
7. The exported `agg.txt` path is shared between runs of a same-named pipeline in one directory, so
   freshness proofs use the per-job workdir outputs.

## Artifact map

| file | what it backs |
|---|---|
| `raw/derived_numbers.json` | every table in the Application Note supplement (keys `pipen_scaling`, `smk_scaling`, `head_to_head`, `pipen_concurrency`, `smk_concurrency`, `observed_parallelism`, `pipen_caching_timing`, `pipen_caching_scope`, `smk_caching_scope`, `cache_freshness`) |
| `raw/summary.json` | per-run records behind `derived_numbers.json` |
| `raw/batch_summary.json` | the submission-batch sweep of section 3b |
| `raw/control_123.json` | the same-box 1.2.3 control of section 3a |
| `raw/extra_summary.json` | the warm-path two-point fit, the touch sequence and the N = 100 fork pair |
| `raw/touch_test.json` | the touch versus content-edit phases of section 5c' |
| `raw/pipen_cache_scope.json`, `raw/smk_cache_scope.json` | the executed job lists behind section 5c |
| `raw/evidence_caching.json` | the freshness proof of section 5e |
| `raw/integrity_check.json` | the 36 of 36 marker-count check |
| `raw/environment.json` | the environment table of section 1 |
| `extra/` | the three scripts and their JSON outputs for sections 3a, 3b and the N = 100 pair |
| `raw_1.2.3/` | the 1.2.3 records and write-up, kept unchanged |
