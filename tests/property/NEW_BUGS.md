# New bugs found in current code while writing property tests

These were observed in the current worktree sources (no library code was patched).

## 1. `utils.update_dict(..., try_list=True)` mutates the parent list in place

```python
from pipen.utils import update_dict

parent = {"a": [{"b": 1}]}
new = {"a": [{"c": 2}]}
result = update_dict(parent, new, try_list=True)
```

- Expected: `parent` is unchanged (`{"a": [{"b": 1}]}`), as the docstring promises
  ("make sure parent does not change"); only `result` contains the merged dict.
- Actual: `parent` becomes `{"a": [{"b": 1, "c": 2}]}` because the shallow top-level copy
  shares the list and the aligned list-item branch writes into it.

## 2. `Pipen.set_data` silently drops extra positional data (length validation regressed)

```python
from pipen import Pipen, Proc

P = type("ProbeProc", (Proc,), {"input": "in"})
pipe = Pipen(name="probe", plugins=[]).set_starts(P)
pipe.set_data(1, 2)
```

- Expected: `PipenSetDataError` reporting that 2 positional inputs were given for 1 start
  process (the behaviour restored by commit 08db202f).
- Actual: no error; `P.input_data` is `1` and the second value is silently discarded
  by `zip(starts, args)`.

## 3. `channel.expand_dir` mutates the input DataFrame when the expanded result has one row

With a directory containing exactly one matching file (run as a `.py` script so pipda can expand `@register_verb` via AST):

```python
import pandas
from pipen.channel import expand_dir

df = pandas.DataFrame([{"path": str(one_file_dir), "other": 0}])
expand_dir(df, col=0, pattern="*", ftype="file", sortby="name", spec=False)
```

- Expected: `df` is unchanged; the expanded rows are returned in the new DataFrame.
- Actual: `df["path"]` is overwritten with the expanded file path. With one expanded row
  `pandas.concat([data], ...)` shares the block, and the later column assignment writes
  through to the input frame; repeating the call on the same DataFrame no longer
  expands the original directory.
