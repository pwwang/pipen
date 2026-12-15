# Implicit invariants — `pipen`

Scope: `pipen` core (commit from origin/master in the `invariants` worktree). Cached results, job signatures and `update_dict` are the shared substrate of every other package in the stack, so counterexamples here are flagged for the optimization task.

Status legend: **proven** = step-by-step argument from cited lines (plus tests where noted); **argued-only** = argued from cited lines and/or a bounded hypothesis search, not a proof; **counterexample found** = minimized failing case saved as an `xfail` test in `tests/test_invariants.py`; **unverified** = not established.

| ID | Invariant | Location | Status | Opt-relevant | Evidence |
|----|-----------|----------|--------|--------------|----------|
| INV-1 | `update_dict(parent, new, try_list=True)` must not mutate `parent` (docstring: 'make sure parent does not change') | `pipen/utils.py:245-318` | counterexample found | YES — `pipen-args` calls this on parser defaults; any caching that assumes pure merge is invalidated | Argument: line 278 shallow-copies the mapping, but for `try_list` lists lines 293 and 300 assign into `out[key][i]`, where `out[key]` is the same list object as `parent[key]`, so parent is mutated. Minimized reproducer fixed as `xfail` test `tests/test_invariants.py::test_update_dict_does_not_mutate_parent_lists` (`{'a': [{'b': 1}]}`, new `{'a': [{'c': 2}]}` mutates parent). |
| INV-2 | A path's mtime reflects changes to the target of a symlink (so a changed symlinked input invalidates the job cache) | `pipen/utils.py:505-584; 587-648` | counterexample found | YES — cache key completeness; job caching invalidates on input mtime | Argument: in `_get_mtime_local` for `S_ISLNK` (513) the directory branch recurses (525-529) but when `dir_depth == 0 or not S_ISDIR` it returns `lst.st_mtime` (522-523), the link's own mtime; same for fake symlinks to files (564-565) and the cloud branch (639-641). Minimized reproducer: symlink to a regular file, modify target → `get_mtime(link, 1)` unchanged; `xfail` test `tests/test_invariants.py::test_get_mtime_detects_target_change_of_symlinked_file`. Existing test `tests/test_job.py::test_caching` covers the non-symlink case. |
| INV-3 | `get_mtime(dir, depth>=1)` equals the maximum mtime over all descendants up to `depth` (directory's own mtime is ignored when depth>0) | `pipen/utils.py:534-584` | proven | No | Argument by induction: base `dir_depth == 0` returns `lstat.st_mtime` (534-535); for a directory at depth d>0 lines 580-584 take `max` over children evaluated at depth d-1, which is 0.0 for an empty dir. For symlinked directories the same recursion is used (525-529). Covered by passing test `tests/test_invariants.py::test_get_mtime_dir_is_max_descendant`. |
| INV-4 | Re-preparing a job with unchanged rendered script does not rewrite `job.script` (preserving its mtime, which the cache signature compares against) | `pipen/job.py:188-240` | proven | YES — script mtime is the cache invalidator (`_job_caching.py:186-196`) | Argument: `prepare` reads the existing script (191-205); it writes only if the file does not exist (207-212) or `old_script != script` (213-240). If unchanged, no write occurs, so mtime stays older than the next signature's `ctime` and `_check_cached` passes. An optimization that rewrites the script unconditionally or changes its content formatting would silently invalidate every cache. |
| INV-5 | The job signature's VAR inputs are compared by Python equality (`==`), not by type-strict serialization | `pipen/_job_caching.py:59-63, 97-104, 198-212` | argued-only | YES — cache-key completeness; a cache keyed on `==`-equal values collides for `1`, `1.0`, `True` | Argument: `cache()` serializes `input_data[inkey] = self.input[inkey]` (63); `_check_cached` compares `sig_indata != self.input[inkey]` (203). TOML round-trip preserves bool/int/float distinct types, but Python `True == 1 == 1.0` makes the comparison succeed for different types. No user-visible stale output was reproduced because the rendered script (also written to disk and compared through mtime) changes for these values; remains a latent key-completeness hazard for any added memoization of rendered scripts. Marked argued-only. |
| INV-6 | A job is reported cached only if `cache` is enabled, `rc == 0`, the signature types match, script is not newer than signature, every declared input is unchanged, and every declared FILE/DIR output exists | `pipen/_job_caching.py:134-358, 360-425` | proven | YES — any faster cache check must preserve all clauses | Argument: property `cached` (360-425) requires `proc_cache` truthy (373), `rc == 0` (391-396), `_check_cached()` true (420), and `force` recomputes signature (397-404). `_check_cached` returns False on type mismatch (161-184), newer script (188-196), any differing/missing/newer input (199-308), differing output or missing output (311-350); an exception in parsing also returns False (352-356). Line 88 compares `outval in (ProcOutputType.FILE, ProcInputType.DIR)`; both are plain strings ('file','dir') so `ProcOutputType.DIR` still matches ('dir') — not a bug. Existing tests: `tests/test_job.py::test_caching`, `::test_input_files_caching`, `::test_mixed_input_caching`. |
| INV-7 | `Template.render(None)` and `Template.render({})` are identical | `pipen/template.py:35-41` | proven | No | Argument: line 41 passes `data or {}` to `_render`, so both falsy values normalize to the same empty mapping. Also tested in `tests/test_template.py` (existing suite). |
| INV-8 | `mark()` metadata is not inherited by subclasses of `Proc`/`ProcGroup` | `pipen/utils.py:748-768; pipen/proc.py:370; pipen/procgroup.py:92` | argued-only | YES — plugins (annotate/deprecated/board) rely on per-class marks; caching marks across classes would be wrong | Argument: for Proc subclasses `Proc.__init_subclass__` assigns a fresh `cls.__meta__ = {'procgroup': None}` (proc.py:370) and ProcGroup does the same (procgroup.py:92), so `getattr(cls, '__meta__', None)` in `mark` (762) is the subclass's own dict and does not touch the base. For arbitrary classes without that reset, `mark` on a subclass whose base has `__meta__` mutates the base dict (762-765) — marked argued-only because the documented contract only covers Proc/ProcGroup. |

## Details
### INV-1
- Invariant: `update_dict(parent, new, try_list=True)` must not mutate `parent` (docstring: 'make sure parent does not change')
- Location: `pipen/utils.py:245-318`
- Status: **counterexample found**
- Optimization relevance: YES — `pipen-args` calls this on parser defaults; any caching that assumes pure merge is invalidated
- Evidence: Argument: line 278 shallow-copies the mapping, but for `try_list` lists lines 293 and 300 assign into `out[key][i]`, where `out[key]` is the same list object as `parent[key]`, so parent is mutated. Minimized reproducer fixed as `xfail` test `tests/test_invariants.py::test_update_dict_does_not_mutate_parent_lists` (`{'a': [{'b': 1}]}`, new `{'a': [{'c': 2}]}` mutates parent).

### INV-2
- Invariant: A path's mtime reflects changes to the target of a symlink (so a changed symlinked input invalidates the job cache)
- Location: `pipen/utils.py:505-584; 587-648`
- Status: **counterexample found**
- Optimization relevance: YES — cache key completeness; job caching invalidates on input mtime
- Evidence: Argument: in `_get_mtime_local` for `S_ISLNK` (513) the directory branch recurses (525-529) but when `dir_depth == 0 or not S_ISDIR` it returns `lst.st_mtime` (522-523), the link's own mtime; same for fake symlinks to files (564-565) and the cloud branch (639-641). Minimized reproducer: symlink to a regular file, modify target → `get_mtime(link, 1)` unchanged; `xfail` test `tests/test_invariants.py::test_get_mtime_detects_target_change_of_symlinked_file`. Existing test `tests/test_job.py::test_caching` covers the non-symlink case.

### INV-3
- Invariant: `get_mtime(dir, depth>=1)` equals the maximum mtime over all descendants up to `depth` (directory's own mtime is ignored when depth>0)
- Location: `pipen/utils.py:534-584`
- Status: **proven**
- Optimization relevance: No
- Evidence: Argument by induction: base `dir_depth == 0` returns `lstat.st_mtime` (534-535); for a directory at depth d>0 lines 580-584 take `max` over children evaluated at depth d-1, which is 0.0 for an empty dir. For symlinked directories the same recursion is used (525-529). Covered by passing test `tests/test_invariants.py::test_get_mtime_dir_is_max_descendant`.

### INV-4
- Invariant: Re-preparing a job with unchanged rendered script does not rewrite `job.script` (preserving its mtime, which the cache signature compares against)
- Location: `pipen/job.py:188-240`
- Status: **proven**
- Optimization relevance: YES — script mtime is the cache invalidator (`_job_caching.py:186-196`)
- Evidence: Argument: `prepare` reads the existing script (191-205); it writes only if the file does not exist (207-212) or `old_script != script` (213-240). If unchanged, no write occurs, so mtime stays older than the next signature's `ctime` and `_check_cached` passes. An optimization that rewrites the script unconditionally or changes its content formatting would silently invalidate every cache.

### INV-5
- Invariant: The job signature's VAR inputs are compared by Python equality (`==`), not by type-strict serialization
- Location: `pipen/_job_caching.py:59-63, 97-104, 198-212`
- Status: **argued-only**
- Optimization relevance: YES — cache-key completeness; a cache keyed on `==`-equal values collides for `1`, `1.0`, `True`
- Evidence: Argument: `cache()` serializes `input_data[inkey] = self.input[inkey]` (63); `_check_cached` compares `sig_indata != self.input[inkey]` (203). TOML round-trip preserves bool/int/float distinct types, but Python `True == 1 == 1.0` makes the comparison succeed for different types. No user-visible stale output was reproduced because the rendered script (also written to disk and compared through mtime) changes for these values; remains a latent key-completeness hazard for any added memoization of rendered scripts. Marked argued-only.

### INV-6
- Invariant: A job is reported cached only if `cache` is enabled, `rc == 0`, the signature types match, script is not newer than signature, every declared input is unchanged, and every declared FILE/DIR output exists
- Location: `pipen/_job_caching.py:134-358, 360-425`
- Status: **proven**
- Optimization relevance: YES — any faster cache check must preserve all clauses
- Evidence: Argument: property `cached` (360-425) requires `proc_cache` truthy (373), `rc == 0` (391-396), `_check_cached()` true (420), and `force` recomputes signature (397-404). `_check_cached` returns False on type mismatch (161-184), newer script (188-196), any differing/missing/newer input (199-308), differing output or missing output (311-350); an exception in parsing also returns False (352-356). Line 88 compares `outval in (ProcOutputType.FILE, ProcInputType.DIR)`; both are plain strings ('file','dir') so `ProcOutputType.DIR` still matches ('dir') — not a bug. Existing tests: `tests/test_job.py::test_caching`, `::test_input_files_caching`, `::test_mixed_input_caching`.

### INV-7
- Invariant: `Template.render(None)` and `Template.render({})` are identical
- Location: `pipen/template.py:35-41`
- Status: **proven**
- Optimization relevance: No
- Evidence: Argument: line 41 passes `data or {}` to `_render`, so both falsy values normalize to the same empty mapping. Also tested in `tests/test_template.py` (existing suite).

### INV-8
- Invariant: `mark()` metadata is not inherited by subclasses of `Proc`/`ProcGroup`
- Location: `pipen/utils.py:748-768; pipen/proc.py:370; pipen/procgroup.py:92`
- Status: **argued-only**
- Optimization relevance: YES — plugins (annotate/deprecated/board) rely on per-class marks; caching marks across classes would be wrong
- Evidence: Argument: for Proc subclasses `Proc.__init_subclass__` assigns a fresh `cls.__meta__ = {'procgroup': None}` (proc.py:370) and ProcGroup does the same (procgroup.py:92), so `getattr(cls, '__meta__', None)` in `mark` (762) is the subclass's own dict and does not touch the base. For arbitrary classes without that reset, `mark` on a subclass whose base has `__meta__` mutates the base dict (762-765) — marked argued-only because the documented contract only covers Proc/ProcGroup.
