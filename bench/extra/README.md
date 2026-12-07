# `extra/` — measurements added in the 1.3.1 revision

These three experiments were written for the 1.3.1 revision and are not part of the original
harness in `../bench/`. Each script is deposited exactly as it ran, with its JSON output beside it,
so every number it backs can be recomputed.

| script | output | what it measures | backs |
|---|---|---|---|
| `run_control_123.py` | `control_123.json` | the previous version (`pipen 1.2.3 + xqute 2.2.0`) re-run on the same idle box and the same DAG, 3 repetitions per size, plus the 301-job cold and warm cache runs | Table S1c, and section 3a of `../bench/RESULTS.md` |
| `run_batch_experiment.py` | `batch_summary.json` | `submission_batch` at 8 (default), 32 and 64 for N = 500, 3 repetitions each, with peak and mean observed concurrency | Table S1d and Table S1a, and section 3b |
| `run_extra_checks.py` | `extra_summary.json` | the warm-path two-point fit (25 and 301 cached jobs), the five-phase `touch` sequence, and the N = 100 pair at `forks = 1` and `forks = 32` | section 5a/5b and 5c′ of `../bench/RESULTS.md`, and `../bench/raw/touch_test.json` |
| `check_batch_output_md5.py`, `check_batch64_md5.py` | printed to stdout, captured in the transcripts | the SHA-256 of the aggregation output at `submission_batch` 8, 32 and 64 | the "byte-identical output" claim of Table S1d |

Notes

- The scripts assume the 1.3.1 virtualenv as `PY` and a writable ext4 scratch directory under
  `/tmp`; both are set at the top of each file, exactly as they ran. `run_control_123.py` points at
  the 1.2.3 virtualenv instead.
- `touch_test.json` in `../bench/raw/` is a typed summary of the `touch_test` key of
  `extra_summary.json`, with the phase descriptions that the supplementary table quotes.
- The 1.2.3 ablation in `../bench_ablation/` was not re-run: it describes the scheduler that 1.3
  replaced, and it is quoted as history in Supplementary Table S2.
