"""Property tests for pipen.channel invariants."""
from __future__ import annotations

import re
import shutil

import pandas
import pytest
from hypothesis import HealthCheck, given, settings, strategies as st
from panpath import PanPath

from pipen.channel import expand_dir



@settings(max_examples=50, deadline=None, database=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(
    names=st.lists(
        st.text(alphabet="abcXY09_-é", min_size=1, max_size=8),
        min_size=1,
        max_size=5,
        unique=True,
    ),
    other=st.text(alphabet="xyz-é", max_size=5),
    reverse=st.booleans(),
)
def test_expand_dir_preserves_columns_and_order(tmp_path, names, other, reverse):
    """expand_dir expands the selected column in place, keeping columns and order."""
    base = tmp_path / "globcase"
    if base.exists():
        shutil.rmtree(base)
    base.mkdir()
    for name in names:
        (base / name).write_text(name)
    (base / "zzz_subdir").mkdir()

    df = pandas.DataFrame([{"path": str(base), "other": other, "n": len(names)}])
    res = expand_dir(
        df,
        col=0,
        pattern="*",
        ftype="file",
        sortby="name",
        reverse=reverse,
        spec=False,
    )
    expected_paths = sorted(
        [str(base / name) for name in names], reverse=reverse
    )
    assert list(res.columns) == ["path", "other", "n"]
    assert res["path"].tolist() == expected_paths
    assert res["other"].tolist() == [other] * len(names)
    assert res["n"].tolist() == [len(names)] * len(names)
    # Expanding by column name gives the same result as by positional index
    df_named = pandas.DataFrame([{"path": str(base), "other": other, "n": len(names)}])
    res_named = expand_dir(
        df_named,
        col="path",
        pattern="*",
        ftype="file",
        sortby="name",
        reverse=reverse,
        spec=False,
    )
    assert res_named["path"].tolist() == expected_paths
    assert list(res_named.columns) == ["path", "other", "n"]
