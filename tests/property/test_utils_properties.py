"""Property tests for pipen.utils invariants."""
from __future__ import annotations

import asyncio
import os
import re
import sys
import textwrap
from copy import deepcopy

import pytest
from hypothesis import HealthCheck, given, settings, strategies as st
from panpath import PanPath

from pipen.pipen import Pipen
from pipen.proc import Proc
from pipen.procgroup import ProcGroup
from pipen.utils import (
    brief_list,
    desc_from_docstring,
    get_marked,
    get_mtime,
    load_pipeline,
    mark,
    path_is_symlink,
    path_is_symlink_sync,
    update_dict,
)



def _canonical_brief(values):
    s = sorted(values)
    out = []
    i = 0
    while i < len(s):
        j = i
        while j + 1 < len(s) and s[j + 1] == s[j] + 1:
            j += 1
        out.append(f"{s[i]}-{s[j]}" if j > i else str(s[i]))
        i = j + 1
    return ", ".join(out)


@settings(max_examples=50, deadline=None, database=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(values=st.lists(st.integers(-20, 20), max_size=30))
def test_brief_list_order_invariant(values):
    """brief_list must compress contiguous runs consistently regardless of input order."""
    expected = _canonical_brief(values)
    assert brief_list(list(values)) == expected
    assert brief_list(list(reversed(values))) == expected
    assert brief_list(sorted(values)) == expected


_REF_NULL = object()


def _ref_update(parent, new, depth, try_list, null_in_list):
    if parent is None and new is None:
        return None
    out = dict(parent or {})
    for key, val in (new or {}).items():
        if (
            try_list
            and isinstance(out.get(key), list)
            and isinstance(val, list)
            and depth != 1
        ):
            for i, item in enumerate(val):
                if (
                    isinstance(item, dict)
                    and i < len(out[key])
                    and isinstance(out[key][i], dict)
                ):
                    out[key][i] = _ref_update(
                        out[key][i], item, depth - 1, True, null_in_list
                    )
                elif i < len(out[key]):
                    if item is null_in_list:
                        continue
                    out[key][i] = item
                else:
                    out[key].append(item)
            continue
        if (
            key not in out
            or not isinstance(val, dict)
            or not isinstance(out[key], dict)
            or depth == 1
        ):
            out[key] = val
        else:
            out[key] = _ref_update(
                out[key], val, depth - 1, try_list, null_in_list
            )
    return out


_scalars = st.integers(-5, 5) | st.text(alphabet="abc-", max_size=3)
_tree = st.recursive(
    _scalars,
    lambda ch: st.dictionaries(
        st.text(alphabet="ab_-", min_size=1, max_size=2),
        ch | st.lists(ch, max_size=3),
        max_size=3,
    ),
    max_leaves=10,
)


@settings(max_examples=50, deadline=None, database=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(
    parent=st.dictionaries(st.text(alphabet="ab_-", min_size=1, max_size=2), _tree, max_size=3),
    new=st.dictionaries(st.text(alphabet="ab_-", min_size=1, max_size=2), _tree, max_size=3),
    depth=st.sampled_from([0, 1]),
    try_list=st.booleans(),
)
def test_update_dict_merge_semantics(parent, new, depth, try_list):
    """update_dict merges nested dicts/lists (try_list) without altering the new mapping."""
    parent_copy = deepcopy(parent)
    new_copy = deepcopy(new)
    snapshot_parent = deepcopy(parent)
    snapshot_new = deepcopy(new)
    got = update_dict(
        parent_copy, new_copy, depth=depth, try_list=try_list, null_in_list=_REF_NULL
    )
    expected = _ref_update(
        snapshot_parent, snapshot_new, depth, try_list, _REF_NULL
    )
    assert got == expected
    assert new_copy == snapshot_new
    if not try_list:
        assert parent_copy == snapshot_parent


_valid_name = st.text(
    alphabet="abcXY09._-éΩ", min_size=1, max_size=8
).filter(lambda s: re.match(r"^[\w.-]+$", s) is not None)


def _empty_settings():
    return None


@settings(max_examples=50, deadline=None, database=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(
    key=st.text(alphabet="abcdefgh_-", min_size=1, max_size=6),
    value=st.one_of(
        st.integers(-9, 9),
        st.text(alphabet="xy-é", max_size=5),
        st.booleans(),
        st.lists(st.integers(-3, 3), max_size=3),
    ),
)
def test_mark_get_marked_meta_contract(key, value):
    """mark/get_marked round-trip metadata on any class, including __meta__ = None."""
    # A class with __meta__ explicitly set to None
    clazz = type("MetaNoneClass", (object,), {"__meta__": None})
    decorated = mark(**{"m_" + key: value})(clazz)
    assert get_marked(decorated, "m_" + key) == value
    assert get_marked(decorated, "m_" + key + "_absent", value) == value
    assert get_marked(decorated, "m_" + key + "_absent") is None

    # mark preserves existing metadata and merges multiple marks
    other = type("MetaExistingClass", (object,), {})
    other.__meta__ = {"existing": 123}
    mark(a=value)(other)
    mark(b=value)(other)
    assert other.__meta__["existing"] == 123
    assert get_marked(other, "a") == value
    assert get_marked(other, "b") == value

    # Proc subclasses do not inherit marks, but marking them works
    class BaseProc(Proc):
        pass

    mark(tag=value)(BaseProc)
    assert get_marked(BaseProc, "tag") == value

    class SubProc(BaseProc):
        pass

    assert get_marked(SubProc, "tag") is None

    # ProcGroup also clears metadata on subclassing
    class BasePG(ProcGroup):
        pass

    mark(tag=value)(BasePG)
    assert get_marked(BasePG, "tag") == value

    class SubPG(BasePG):
        pass

    assert get_marked(SubPG, "tag") is None


_MODULE_SRC = """
import sys
from pipen import Proc, Pipen

class LoadProc(Proc):
    input = "in"
    captured = list(sys.argv)
    script = "true"

class LoadPipe(Pipen):
    name = "LoadPipe"
    starts = [LoadProc]
"""


@settings(max_examples=50, deadline=None, database=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(
    argv0=st.text(alphabet="abc-_@", min_size=1, max_size=8),
    argv1p=st.lists(st.text(alphabet="abc-_ -=é", max_size=6), max_size=4),
)
def test_load_pipeline_argv_restore_and_spec(tmp_path, argv0, argv1p):
    """load_pipeline exposes custom argv while loading, then restores sys.argv."""
    modfile = tmp_path / "lpmod.py"
    modfile.write_text(_MODULE_SRC)
    old_argv = list(sys.argv)
    try:
        sys.argv = ["orig", "keep"]
        pipeline = asyncio.run(
            load_pipeline(f"{modfile}:LoadProc", argv0=argv0, argv1p=argv1p)
        )
        try:
            assert pipeline.name == "LoadProcPipeline"
            assert pipeline.starts[0].captured == [argv0] + list(argv1p)
            assert pipeline.workdir.name == pipeline.name
            assert sys.argv == ["orig", "keep"]
        finally:
            pipeline.plugin_context.__exit__(None, None, None)
    finally:
        sys.argv = old_argv


@settings(max_examples=50, deadline=None, database=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(
    forks=st.integers(1, 8),
    cache=st.booleans(),
    loglevel=st.sampled_from(["debug", "info", "warning"]),
)
def test_load_pipeline_pipen_instance_kwargs(tmp_path, forks, cache, loglevel):
    """load_pipeline(Pipen_instance, **kwargs) folds kwargs into the instance config."""
    proc_cls = type("LPKwProc", (Proc,), {"input": "in", "script": "true"})
    pipe = Pipen(
        name="load_pipe_kwargs",
        workdir=PanPath(tmp_path) / ".pipen",
        outdir=PanPath(tmp_path) / "out",
        plugins=[],
    )
    pipe.set_starts(proc_cls)
    try:
        loaded = asyncio.run(
            load_pipeline(
                pipe, forks=forks, cache=cache, loglevel=loglevel
            )
        )
        assert loaded is pipe
        assert pipe._kwargs["forks"] == forks
        assert pipe._kwargs["cache"] is cache
        assert pipe._kwargs["loglevel"] == loglevel
        assert pipe.config.forks == forks
        assert pipe.config.cache is cache
        assert pipe.config.loglevel == loglevel
        assert str(pipe.workdir) == str(PanPath(tmp_path) / ".pipen" / pipe.name)
    finally:
        pipe.plugin_context.__exit__(None, None, None)

    # invalid object types are rejected with TypeError
    with pytest.raises(TypeError):
        asyncio.run(load_pipeline(12345))


@settings(max_examples=50, deadline=None, database=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(
    contents=st.binary(max_size=64).filter(
        lambda b: not (
            8 <= len(b) <= 4096
            and (b.startswith(b"symlink:") or b.startswith(b"pipen-symlink:"))
        )
    )
)
def test_get_mtime_regular_and_char_devices(tmp_path, contents):
    """Regular files report their own mtime; character devices report 0.0."""
    f = tmp_path / "regular"
    f.write_bytes(contents)
    os.utime(f, (1000000000.0, 1000000000.0))
    got0 = asyncio.run(get_mtime(PanPath(f), dir_depth=0))
    got1 = asyncio.run(get_mtime(PanPath(f)))
    expected = os.stat(f).st_mtime
    assert got0 == pytest.approx(expected)
    assert got1 == pytest.approx(expected)

    # missing path
    assert asyncio.run(get_mtime(PanPath(tmp_path) / "missing")) == 0.0

    # character device and symlink to character device
    if os.path.exists(os.devnull):
        assert asyncio.run(get_mtime(PanPath(os.devnull))) == 0.0
        assert asyncio.run(get_mtime(PanPath(os.devnull), dir_depth=0)) == 0.0
        link = tmp_path / "nullink"
        if link.exists() or link.is_symlink():
            link.unlink()
        link.symlink_to(os.devnull)
        assert asyncio.run(get_mtime(PanPath(link))) == 0.0


@settings(max_examples=50, deadline=None, database=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(
    prefix=st.sampled_from(
        [b"pipen-symlink:", b"symlink:", b"other:", b"pipen-sym", b"symlin"]
    ),
    tail=st.binary(max_size=80),
    pad_size=st.sampled_from([0, 0, 0, 1, 40, 4020, 4200]),
)
def test_fake_symlink_detection_and_mtime(tmp_path, prefix, tail, pad_size):
    """Fages fake-symlink markers are size-bounded and corrupt markers never crash."""
    case = tmp_path / "symcase"
    if case.exists():
        import shutil

        shutil.rmtree(case)
    case.mkdir()

    f = case / "file"
    content = prefix + tail + b"x" * pad_size
    f.write_bytes(content)
    head = content[:14]
    expected_symlink = 8 <= len(content) <= 4096 and (
        head == b"pipen-symlink:" or head.startswith(b"symlink:")
    )
    assert path_is_symlink_sync(PanPath(f)) is expected_symlink
    assert asyncio.run(path_is_symlink(PanPath(f))) is expected_symlink

    # A real symlink is always a symlink, even when dangling
    link = case / "link"
    link.symlink_to(case / "does-not-exist")
    assert path_is_symlink_sync(PanPath(link)) is True
    assert asyncio.run(path_is_symlink(PanPath(link))) is True

    # Corrupt marker with invalid UTF-8 is treated as a plain file for mtime
    corrupt = case / "corrupt"
    corrupt.write_bytes(b"pipen-symlink:" + b"\xff\xfe" + tail[:20])
    os.utime(corrupt, (1000000100.0, 1000000100.0))
    expected_mtime = os.lstat(corrupt).st_mtime
    assert asyncio.run(get_mtime(PanPath(corrupt))) == pytest.approx(expected_mtime)

    # Marker pointing to an existing directory follows that directory
    target = case / "target"
    target.mkdir()
    child = target / "child"
    child.write_bytes(b"child")
    os.utime(child, (1000000200.0, 1000000200.0))
    marker = case / "dirmarker"
    marker.write_bytes(b"pipen-symlink:" + str(target).encode())
    assert asyncio.run(get_mtime(PanPath(marker))) == pytest.approx(1000000200.0)


@settings(max_examples=50, deadline=None, database=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(
    summary=st.text(alphabet="abcXYZ09_-é ", min_size=1, max_size=10).filter(
        lambda s: s.strip() != ""
    )
)
def test_desc_from_docstring_inheritance(summary):
    """desc_from_docstring takes the first paragraph and falls back through Proc bases."""
    clean = " ".join(summary.split())
    BaseDoc = type("BaseDocProc", (Proc,), {"__doc__": f"\n\n  {clean}\n  second line\n\nignored"})
    ChildDoc = type("ChildDocProc", (BaseDoc,), {"__doc__": None})
    assert desc_from_docstring(ChildDoc, Proc) == clean + " second line"
    assert desc_from_docstring(BaseDoc, Proc) == clean + " second line"
    OwnDoc = type("OwnDocProc", (BaseDoc,), {"__doc__": f"{clean}\n\nignored"})
    assert desc_from_docstring(OwnDoc, Proc) == clean
