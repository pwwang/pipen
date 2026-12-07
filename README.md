# pipen — benchmark evidence, harness and reproduction scripts

This branch is the **frozen evidence pack** for the *Bioinformatics* (OUP) Application Note
"pipen: an AI-friendly Python framework for declarative, cache-aware, and scheduler-independent
pipeline execution". Every measured number in the note and in its Supplementary Tables S1 to S3 and
Note S1 is computed from the files here and from nothing else. Nothing was re-measured, re-typed or
extrapolated when the pack was assembled.

The pack holds two sessions. `bench/raw/` is the submitted revision: **pipen 1.3.1 with xqute 2.3.5**,
measured on an idle machine. `bench/raw_1.2.3/` keeps the previous revision unchanged, including its
own write-up `RESULTS_1.2.3.md`, because Supplementary Table S1c and Supplementary Table S2 quote it.
`bench/extra/` holds the three experiments that were added for the 1.3.1 revision (the same-box
control of 1.2.3, the `submission_batch` sweep, and the warm-path, touch and fork-pair measurements),
each with its JSON output.

The paths named in the supplement's *source* column are relative to this branch root, e.g.
`bench/raw/derived_numbers.json`, `bench_ablation/raw/derived_ablation.json`,
`bench/raw/touch_test.json`.

| Directory | What it holds | What it backs |
|---|---|---|
| `bench/` | The harness: both DAG definitions (`bench_pipen_dag.py`, `bench_cache_dag.py`), their Snakemake equivalents (`smk_dag/Snakefile`, `smk_cache/Snakefile`), the drivers, the analysis chain, `RESULTS.md` for the submitted 1.3.1 revision, and the frozen `raw/` records (per-run JSON, full stdout logs of every pipen and Snakemake run, per-job marker logs) | the paper's Results section and Supplementary Table S1 |
| `bench/raw_1.2.3/` | The previous revision's records and write-up, kept unchanged | Supplementary Tables S1c and S2, which quote them |
| `bench/extra/` | The three experiments added for the 1.3.1 revision, with their JSON outputs and the batch-output hash checks | Tables S1c, S1d and the warm-path and touch numbers |
| `bench_ablation/` | The 1.2 scheduler-wait ablation: arms A–F, the timed matrix, the correctness matrix, the await-site census, `RESULTS_ABLATION.md` and its `raw/` records | Supplementary Table S2, as history |
| `bench_portability/` | The portability work: `PORTABILITY.md`, the pristine copies of the harness files it modified, and a reduced-size clean-environment replay (`out_clean_run/`, `out_archive_replay/`) | the reproduction path: it shows the harness runs on a different machine and at reduced size |
| `ai_demo/` | The agent-surface evidence: `RESULTS_AI.md` plus the raw CLI and MCP captures | the "surface seen by agents" paragraph and the AI-friendly claim |

Each of those four directories carries its own `README.md` saying what it holds, what it backs and
what to read first; this file is the index to them.

## Reproduction

```bash
bash bench/setup_env.sh                 # creates the two virtualenvs, writes bench.local.env locally
bash bench/run_all.sh /tmp/bench-out    # the whole table in one command
```

The harness is self-locating: paths and protocol sizes come from `bench/bench.env`, overridable
per run with `BENCH_<KEY>=...`. `bench/bench.local.env` is deliberately **not** part of this
branch (it records the author's virtualenv locations); `setup_env.sh` recreates it.

The vintage chain that actually produced raw/ ships alongside (`setup.sh`, `verify.sh`,
`driver_pipen.py`, `driver_smk.py`, `touch_test2.py`, `analyse_all.py`, `make_report.py`,
the `run_*.sh` wrappers), so the archived numbers stay reproducible with the scripts that made
them.

## Machine, and known deviations

The timings come from a WSL2 Ubuntu 24.04 box on Windows 11: 32 logical CPUs (13th Gen Intel
Core i9-13900), 47 GiB RAM, workdir on ext4 (no 9p/Windows filesystem in any timing). Full
inventory in `bench/raw/environment.json` and `bench/raw/env_raw.txt`. The 1.3.1 session ran with
no unrelated load on the box (`loadavg` below 1.5 on 32 cores); the archived 1.2.3 session ran
under four CPU-burning background processes (`loadavg` 4.4–7.0), which is why the same-box control
in `bench/extra/` exists.

- The frozen `raw/` and `raw_1.2.3/` trees are byte-for-byte as produced, and **were not rewritten**: their log
  and JSON text still contains the author's absolute paths and WSL home paths. That text is the
  evidence. Scripts are likewise deposited as they ran.
- `bench.local.env` is not deposited; the two virtualenvs are recreated by `setup_env.sh`.
- Versions must match to reproduce timings; see `bench/raw/environment.json` (pipen 1.3.1,
  xqute 2.3.5, Python 3.12.16, pandas 3.1.2, Snakemake 9.27.0) and
  `bench/raw_1.2.3/environment.json` for the previous revision.

## Integrity

`MANIFEST.txt` lists every deposited file except itself and this README, with its size and
SHA-256 — 704 files, 6681410 bytes.

## Licence

MIT, the same licence as pipen (see `LICENSE`).
