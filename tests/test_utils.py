import pytest
import pipen
from uuid import uuid4
from pathlib import Path
from panpath import PanPath
from pipen.utils import (
    brief_list,
    desc_from_docstring,
    get_logger,
    get_mtime,
    get_shebang,
    ignore_firstline_dedent,
    strsplit,
    truncate_text,
    update_dict,
    copy_dict,
    mark,
    get_marked,
    _get_obj_from_spec,
    load_pipeline,
    path_is_symlink,
    path_is_symlink_sync,
    path_symlink_to,
)
from pipen.proc import Proc
from pipen.procgroup import ProcGroup
from pipen.exceptions import ConfigurationError

from .helpers import BUCKET

HERE = PanPath(__file__).parent.resolve()


@pytest.fixture
def uid():
    return uuid4()


@pytest.mark.forked
def test_get_logger(caplog):
    logger = get_logger("test", "info")
    logger.debug("debug message")
    assert "debug message" not in caplog.text


@pytest.mark.forked
def test_brief_list():
    assert brief_list([1]) == "1"
    assert brief_list([1, 2, 3]) == "1-3"


@pytest.mark.forked
async def test_get_mtime_dir():
    package_dir = Path(pipen.__file__).parent
    mtime = await get_mtime(package_dir, 2)
    assert mtime > 0


@pytest.mark.forked
async def test_get_mtime_symlink_dir(tmp_path):
    tmp_path = PanPath(tmp_path)
    dir = tmp_path / "dir"
    dir.mkdir()
    file = dir / "file"
    file.touch()
    link = tmp_path / "link"
    link.symlink_to(dir)
    mtime = await get_mtime(link, 2)
    assert mtime > 0


@pytest.mark.forked
async def test_get_mtime_cloud_file():
    file = PanPath(f"{BUCKET}/pipen-test/channel/test1.txt")
    mtime = await get_mtime(file)
    assert mtime > 0


@pytest.mark.forked
async def test_get_mtime_char_device():
    p = PanPath("/dev/null")
    mtime = await get_mtime(p)
    assert mtime == 0.0


@pytest.mark.forked
async def test_get_mtime_symlink_to_cloud_dir(tmp_path):
    tmp_path = PanPath(tmp_path)
    link = tmp_path / "link"
    await path_symlink_to(link, PanPath(f"{BUCKET}/pipen-test/channel"))
    # get the mtime of the link itself
    lmtime = await get_mtime(link, 0)
    # get the mtime of the target dir, this should be older than the link mtime
    mtime = await get_mtime(link)
    assert mtime < lmtime


@pytest.mark.forked
async def test_get_mtime_cloud_symlink_to_cloud_dir():
    link = PanPath(f"{BUCKET}/pipen-test/link_to_channel")
    await path_symlink_to(link, PanPath(f"{BUCKET}/pipen-test/channel"))
    # get the mtime of the link itself
    lmtime = await get_mtime(link, 0)
    # get the mtime of the target dir, this should be older than the link mtime
    mtime = await get_mtime(link)
    assert mtime < lmtime


@pytest.mark.forked
def test_desc_from_docstring():
    class Base:
        ...

    class Obj1(Base):
        """

        abc
        def

        """

    desc = desc_from_docstring(Obj1, Base)
    assert desc == "abc def"


@pytest.mark.forked
def test_update_dict():
    assert update_dict(None, None) is None
    assert update_dict({}, None) == {}
    assert update_dict(None, {}) == {}
    assert update_dict({"a": 1}, {"b": 2}) == {"a": 1, "b": 2}
    assert update_dict({"a": 1}, {"a": 2}) == {"a": 2}
    assert update_dict({"a": {"b": 1}}, {"a": {"c": 2}}) == {
        "a": {"b": 1, "c": 2}
    }
    assert update_dict({"a": {"b": 1}}, {"a": {"c": 2}}, depth=1) == {
        "a": {"c": 2}
    }
    assert update_dict(
        {"a": {"b1": {"c": 1, "d": 2}, "b2": {"c": 1, "d": 2}}},
        {"a": {"b1": {"c": 2}}},
    ) == {"a": {"b1": {"c": 2, "d": 2}, "b2": {"c": 1, "d": 2}}}

    assert update_dict(
        {"a": {"b1": {"c": 1, "d": 2}, "b2": {"c": 1, "d": 2}}},
        {"a": {"b1": {"c": 2}}},
        depth=2,
    ) == {"a": {"b1": {"c": 2}, "b2": {"c": 1, "d": 2}}}

    assert update_dict(
        {"a": {"b1": {"c": 1, "d": 2}, "b2": {"c": 1, "d": 2}}},
        {"a": {"b1": {"c": 2}}},
        depth=1,
    ) == {"a": {"b1": {"c": 2}}}

    assert update_dict(
        {"a": [{"b": 1}]},
        {"a": [{"c": 2}]},
        try_list=True,
    ) == {"a": [{"b": 1, "c": 2}]}

    assert update_dict(
        {"a": [{"b": 1}, {"b": 2}]},
        {"a": [{"c": 2}]},
        try_list=True,
    ) == {"a": [{"b": 1, "c": 2}, {"b": 2}]}

    assert update_dict(
        {"a": [{"b": 1}]},
        {"a": 2},
        try_list=True,
    ) == {"a": 2}

    assert update_dict(
        {"a": {"b": 1}},
        {"a": [2]},
        try_list=True,
    ) == {"a": [2]}

    assert update_dict(
        {"a": [1, 2]},
        {"a": [2]},
        try_list=True,
    ) == {"a": [2, 2]}

    assert update_dict(
        {"a": [1, 2]},
        {"a": [2, 3, 4]},
        try_list=True,
    ) == {"a": [2, 3, 4]}

    null = object()
    assert update_dict(
        {"a": [1, 2]},
        {"a": [null, null, 4]},
        try_list=True,
        null_in_list=null,
    ) == {"a": [1, 2, 4]}


@pytest.mark.forked
def test_copy_dict():
    dic = {"a": {"b": 1, "c": 2}, "d": [3, 4]}
    copied = copy_dict(dic, depth=1)
    assert copied == {"a": {"b": 1, "c": 2}, "d": [3, 4]}
    assert copied is not dic
    assert copied["a"] is dic["a"]
    assert copied["d"] is dic["d"]

    copied = copy_dict(dic, depth=2)
    assert copied == {"a": {"b": 1, "c": 2}, "d": [3, 4]}
    assert copied is not dic
    assert copied["a"] is not dic["a"]
    assert copied["d"] is dic["d"]


@pytest.mark.forked
def test_strsplit():
    assert strsplit("a ,b ", ",", trim=None) == ["a ", "b "]
    assert strsplit("a , b", ",", trim="left") == ["a ", "b"]
    assert strsplit("a , b", ",", trim="right") == ["a", " b"]


@pytest.mark.forked
def test_get_shebang():
    assert get_shebang("") is None
    assert get_shebang("#!bash") == "bash"
    assert get_shebang("#!bash \n") == "bash"


@pytest.mark.forked
def test_ignore_firstline_dedent():
    text = """

    a
    """
    assert ignore_firstline_dedent(text) == "a\n"


@pytest.mark.forked
def test_truncate_text():
    assert truncate_text("abcd", 2) == "a…"


@pytest.mark.forked
def test_mark():
    @mark(a=1)
    class P1(pipen.Proc):
        ...

    assert get_marked(P1, "a") == 1

    class P2(P1):
        ...

    assert get_marked(P2, "a", None) is None

    P3 = pipen.Proc.from_proc(P1)
    assert get_marked(P3, "a") is None

    class X:
        ...

    assert get_marked(X, "a", None) is None

    @mark(a=1)
    class Y:
        ...

    assert get_marked(Y, "a") == 1

    class Z(Y):
        ...

    # Marks inherited, as Y/Z are not Proc nor ProcGroup
    assert get_marked(Z, "a", None) == 1


@pytest.mark.forked
def test_get_obj_from_spec():
    with pytest.raises(ValueError):
        _get_obj_from_spec("a.b.c")

    obj = _get_obj_from_spec(f"{HERE}/helpers.py:SimpleProc")
    assert obj.name == "SimpleProc"

    obj = _get_obj_from_spec("pipen:Pipen")
    assert obj is pipen.Pipen


@pytest.mark.forked
async def test_load_pipeline(tmp_path):
    with pytest.raises(TypeError):
        await load_pipeline(f"{HERE}/helpers.py:create_dead_link")
    with pytest.raises(TypeError):
        await load_pipeline(ConfigurationError)

    # Proc
    pipeline = await load_pipeline(f"{HERE}/helpers.py:SimpleProc")
    assert pipeline.name == "SimpleProcPipeline"

    # ProcGroup
    class PG(ProcGroup):
        ...

    pg = PG()

    @pg.add_proc()
    class P1(Proc):
        pass

    pipeline = await load_pipeline(PG)
    assert pipeline.name == "PG"

    pipeline = await load_pipeline(f"{HERE}/helpers.py:PipenIsLoading")
    assert pipeline.name == "PipenIsLoading"
    assert pipeline.starts[0].name == "SimpleProc"
    assert len(pipeline.procs) == 1


@pytest.mark.forked
async def test_load_pipeline_pipen_object(tmp_path):
    p = await load_pipeline(f"{HERE}/helpers.py:pipeline", a=1)
    assert p._kwargs["a"] == 1


@pytest.mark.forked
# To avoid: Another plugin named simpleplugin has already been registered.
async def test_is_load_pipeline_with_help(tmp_path):
    pipeline = await load_pipeline(
        f"{HERE}/helpers.py:PipenIsLoading",
        "_",  # not @pipen
        ["--help"],
    )
    assert pipeline.name == "PipenIsLoading"
    assert pipeline.starts[0].name == "SimpleProc"
    assert len(pipeline.procs) == 1


async def test_path_is_symlink(tmp_path):
    link = PanPath(tmp_path) / "link"
    await path_symlink_to(link, tmp_path / "target")
    assert await path_is_symlink(link)

    fake_symlink = PanPath(tmp_path) / "fake_symlink"
    await path_symlink_to(fake_symlink, PanPath(f"{BUCKET}/target"))
    assert await path_is_symlink(fake_symlink)
    assert path_is_symlink_sync(fake_symlink)

    nonexist_file = PanPath(tmp_path) / "nonexist"
    assert not await path_is_symlink(nonexist_file)
    assert not path_is_symlink_sync(nonexist_file)

    d = PanPath(tmp_path) / "dir"
    await d.a_mkdir()
    assert not await path_is_symlink(d)
    assert not path_is_symlink_sync(d)

    small_file = PanPath(tmp_path) / "small.txt"
    small_file.write_text("hello world 12345")
    assert not await path_is_symlink(small_file)

    tiny_file = PanPath(tmp_path) / "tiny.txt"
    tiny_file.write_text("hi")
    assert not await path_is_symlink(tiny_file)


async def test_get_mtime_local_symlinks_and_fake_symlinks(tmp_path):
    import os

    # Broken local symlink -> 0.0
    broken = tmp_path / "broken_link"
    broken.symlink_to(tmp_path / "does_not_exist")
    assert await get_mtime(broken) == 0.0

    # Local symlink to char device (/dev/null) -> 0.0
    devnull_link = tmp_path / "devnull_link"
    devnull_link.symlink_to("/dev/null")
    assert await get_mtime(devnull_link) == 0.0

    # Local symlink to a regular file -> link's own lstat mtime
    target_file = tmp_path / "target.txt"
    target_file.write_text("content")
    file_link = tmp_path / "file_link"
    file_link.symlink_to(target_file)
    assert await get_mtime(file_link, 1) == os.lstat(file_link).st_mtime

    # Fake pipen-symlink to a local directory vs local file
    target_dir = tmp_path / "target_dir"
    target_dir.mkdir()
    inner = target_dir / "inner.txt"
    inner.write_text("inner")
    os.utime(inner, (inner.stat().st_mtime - 50,) * 2)

    fake_dir_link = tmp_path / "fake_dir_link"
    fake_dir_link.write_text(f"pipen-symlink:{target_dir}")
    assert await get_mtime(fake_dir_link, 0) == os.lstat(fake_dir_link).st_mtime
    assert await get_mtime(fake_dir_link, 1) == os.lstat(inner).st_mtime

    fake_file_link = tmp_path / "fake_file_link"
    fake_file_link.write_text(f"pipen-symlink:{target_file}")
    assert await get_mtime(fake_file_link, 1) == os.lstat(fake_file_link).st_mtime

    # Missing local path -> 0.0
    assert await get_mtime(tmp_path / "missing_path") == 0.0

    # String path -> works without pre-wrapping in PanPath
    assert await get_mtime(str(target_file)) == os.lstat(target_file).st_mtime


async def test_get_mtime_corrupt_fake_symlink_does_not_raise(tmp_path):
    import os

    corrupt = tmp_path / "corrupt_fake_link"
    corrupt.write_bytes(b"pipen-symlink:" + b"\xff\xfe\x80\x81")

    # The corrupt payload is treated as a plain file: no exception, own mtime.
    assert await get_mtime(PanPath(corrupt), 1) == os.stat(corrupt).st_mtime

    # It is still recognized as a fake symlink by its prefix.
    assert await path_is_symlink(PanPath(corrupt)) is True


async def test_get_mtime_cloud_fake_symlink_corrupt_bytes(tmp_path, monkeypatch):
    import os

    corrupt = tmp_path / "corrupt_fake_link"
    corrupt.write_bytes(b"pipen-symlink:" + b"\xff\xfe\x80\x81")

    # Force the cloud/async branch of get_mtime.
    monkeypatch.setattr("pipen.utils._is_local_path", lambda path: False)

    # The corrupt marker is treated as a plain file: no exception, own mtime.
    assert await get_mtime(PanPath(corrupt), 1) == os.stat(corrupt).st_mtime
