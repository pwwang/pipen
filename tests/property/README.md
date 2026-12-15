# Property tests for pipen

Property tests for general runtime invariants restored by pipen's historical fixes
(argument propagation, inheritance/merge semantics, ordering, symlink/mtime handling,
scheduler configuration, hook lifecycle, and channel expansion).

Run from the repository root:

```bash
/home/pwwang/github/pipen/.venv/bin/python -m pytest tests/property -p no:cacheprovider -o addopts="" -q
```

Hypothesis settings: `max_examples=50`, `deadline=None`, `database=None` (plus
`function_scoped_fixture` suppression where `tmp_path` is used). All tests are offline,
deterministic, and write only under `tmp_path`. `mapping.json` maps every fixes.json commit to a test or a specific reason; `MAPPING.md` lists invariants and all commits.
