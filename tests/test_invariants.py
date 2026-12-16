import asyncio, os
import pytest
from hypothesis import given, settings, strategies as st

from pipen.utils import update_dict, get_mtime, strsplit, is_valid_name


@given(st.text(max_size=20), st.characters(min_codepoint=33, max_codepoint=126))
@settings(max_examples=100, deadline=None)
def test_strsplit_none_trim_roundtrip(s, sep):
    assert sep.join(strsplit(s, sep, trim=None)) == s


def test_is_valid_name_examples():
    assert is_valid_name("foo_bar.baz-1")
    assert not is_valid_name("")
    assert not is_valid_name("a b")
    assert not is_valid_name("a/b")


def test_update_dict_deep_merge_does_not_mutate_nested_dicts():
    parent = {"a": {"b": 1}, "keep": 1}
    out = update_dict(parent, {"a": {"c": 2}})
    assert out == {"a": {"b": 1, "c": 2}, "keep": 1}
    assert parent == {"a": {"b": 1}, "keep": 1}


@pytest.mark.xfail(strict=True, reason=(
    "update_dict(parent, new, try_list=True) mutates parent['a'] in place: "
    "out is a shallow copy so out['a'] aliases parent['a'] and line 293 "
    "writes into the shared list, contradicting the docstring "
    "'make sure parent does not change'."
))
def test_update_dict_does_not_mutate_parent_lists():
    parent = {"a": [{"b": 1}]}
    update_dict(parent, {"a": [{"c": 2}]}, try_list=True)
    assert parent == {"a": [{"b": 1}]}


def test_get_mtime_dir_is_max_descendant(tmp_path):
    d = tmp_path / "d"
    (d / "sub").mkdir(parents=True)
    f1 = d / "a.txt"
    f2 = d / "sub" / "b.txt"
    f1.write_text("a")
    f2.write_text("b")
    os.utime(f1, (1000, 1000))
    os.utime(f2, (2000, 2000))
    assert asyncio.run(get_mtime(d, 1)) == max(1000, os.lstat(d / "sub").st_mtime)
    assert asyncio.run(get_mtime(d, 2)) == 2000
    assert asyncio.run(get_mtime(d, 0)) == os.lstat(d).st_mtime


@pytest.mark.xfail(strict=True, reason=(
    "get_mtime of a real symlink to a regular file returns the link's own "
    "mtime (pipen/utils.py:522-523), so modifying the target does not change "
    "the cached input mtime and a pipen job stays cached with stale input."
))
def test_get_mtime_detects_target_change_of_symlinked_file(tmp_path):
    target = tmp_path / "target.txt"
    link = tmp_path / "link.txt"
    target.write_text("v1")
    os.symlink(target, link)
    before = asyncio.run(get_mtime(link, 1))
    st = os.stat(target)
    os.utime(target, (st.st_atime, st.st_mtime + 100))
    after = asyncio.run(get_mtime(link, 1))
    assert after > before


def test_get_mtime_symlink_to_dir_recurses(tmp_path):
    target = tmp_path / "tdir"
    target.mkdir()
    f = target / "x"
    f.write_text("x")
    os.utime(f, (1000, 1000))
    link = tmp_path / "ldir"
    os.symlink(target, link)
    assert asyncio.run(get_mtime(link, 1)) == 1000
