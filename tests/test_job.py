import pytest
import os
import time
from pathlib import Path
from unittest.mock import MagicMock

from panpath import PanPath
from xqute.path import SpecPath, MountedPath, CloudPath
from pipen import Proc
from pipen.job import Job, _process_input_file_or_dir
from pipen.exceptions import (
    ProcInputTypeError,
    ProcOutputNameError,
    ProcOutputTypeError,
    ProcOutputValueError,
    TemplateRenderingError,
)

from .helpers import (  # noqa: F401
    BUCKET,
    ErrorProc,
    FileInputProc,
    FileInputProcToDiff,
    FileInputsProc,
    FixedOutputFileProc,
    MixedInputProc,
    DirOutputProc,
    NormalProc,
    OutputAbsPathProc,
    OutputNoNameErrorProc,
    OutputRenderErrorProc,
    OutputWrongTypeProc,
    ScriptRenderErrorProc,
    SimpleProc,
    pipen,
    infile,
    infile1,
    infile2,
    create_dead_link,
)


@pytest.mark.forked
def test_caching(caplog, pipen, infile):
    proc = Proc.from_proc(FileInputProc, input_data=[infile])
    pipen.set_starts(proc).run()

    pipen.set_starts(proc).run()

    assert caplog.text.count("Cached jobs:") == 1


@pytest.mark.forked
def test_input_files_caching(caplog, pipen, infile):
    proc = Proc.from_proc(FileInputsProc, input_data=[[infile, infile]])
    pipen.set_starts(proc).run()

    pipen.set_starts(proc).run()
    assert caplog.text.count("Cached jobs:") == 1


@pytest.mark.forked
def test_input_files_caching_single_file(caplog, pipen, infile):
    proc = Proc.from_proc(FileInputsProc, input_data=[infile])
    pipen.set_starts(proc).run()

    pipen.set_starts(proc).run()
    assert caplog.text.count("Cached jobs:") == 1


@pytest.mark.forked
def test_mixed_input_caching(caplog, pipen, infile):
    proc = Proc.from_proc(MixedInputProc, input_data=[("in", infile)])
    pipen.set_starts(proc).run()

    pipen.set_starts(proc).run()
    assert caplog.text.count("Cached jobs:") == 1


@pytest.mark.forked
async def test_clear_output_dead_link(pipen, infile):
    outfile = PanPath(pipen.outdir) / "proc" / "infile"
    await outfile.parent.a_mkdir(parents=True, exist_ok=True)
    await create_dead_link(outfile)
    assert not outfile.is_file() and outfile.is_symlink()

    proc = Proc.from_proc(FileInputProc, input_data=[infile])
    # dead link can be cleared!
    await pipen.set_starts(proc).async_run()
    assert outfile.is_file() and outfile.exists()


@pytest.mark.forked
def test_clear_outfile(pipen, infile):
    outfile = Path(pipen.outdir) / "proc" / "infile"
    outfile.parent.mkdir(parents=True, exist_ok=True)
    outfile.write_text("")

    proc = Proc.from_proc(FileInputProc, input_data=[infile])

    pipen.set_starts(proc).run()
    assert outfile.read_text() == "in"


@pytest.mark.forked
def test_dir_output_auto_created(pipen):
    proc = Proc.from_proc(DirOutputProc, input_data=[1])
    pipen.set_starts(proc).run()
    outdir = pipen.outdir / "proc" / "outdir"
    assert outdir.is_dir()


@pytest.mark.forked
def test_clear_outdir(pipen):

    outdir = Path(pipen.outdir) / "proc_job_clear_outdir" / "outdir"
    outdir.mkdir(parents=True, exist_ok=True)
    outfile = outdir / "outfile"
    outfile.write_text("def")

    proc_job_clear_outdir = Proc.from_proc(
        DirOutputProc,
        input_data=["abc"],
        cache=False,
    )
    # outdir cleared
    pipen.set_starts(proc_job_clear_outdir).run()

    assert outdir.joinpath("outfile").read_text().strip() == "abc"


@pytest.mark.forked
def test_check_cached_input_or_output_different(caplog, pipen, infile1, infile2):

    proc_io_diff1 = Proc.from_proc(FileInputProcToDiff, input_data=[infile1])
    proc_io_diff2 = Proc.from_proc(
        FileInputProcToDiff, name="proc_io_diff1", input_data=[infile2]
    )
    pipen.set_starts(proc_io_diff1).run()

    caplog.clear()
    pipen.set_starts(proc_io_diff2).run()
    pipen.build_proc_relationships()  # not redoing it.
    assert "Not cached (input in:file is different)" in caplog.text


@pytest.mark.forked
def test_check_cached_input_or_output_types_different(caplog, pipen, infile1):
    class FileInputProcToDiff2(FileInputProcToDiff):
        input = "in:var"

    proc_io_diff1 = Proc.from_proc(FileInputProcToDiff, input_data=[str(infile1)])
    proc_io_diff2 = Proc.from_proc(
        FileInputProcToDiff2, name="proc_io_diff1", input_data=[str(infile1)]
    )
    pipen.set_starts(proc_io_diff1).run()

    caplog.clear()
    pipen.set_starts(proc_io_diff2).run()
    pipen.build_proc_relationships()
    assert "Not cached (input or output types are different)" in caplog.text


@pytest.mark.forked
def test_check_cached_input_variable_different(caplog, pipen):
    class FileInputProcToDiff2(FileInputProcToDiff):
        input = "in:var"

    proc_io_diff1 = Proc.from_proc(FileInputProcToDiff2, input_data=["x"])
    proc_io_diff2 = Proc.from_proc(
        FileInputProcToDiff2, name="proc_io_diff1", input_data=["y"]
    )
    pipen.set_starts(proc_io_diff1).run()

    caplog.clear()
    pipen.set_starts(proc_io_diff2).run()
    pipen.build_proc_relationships()
    assert "Not cached (input in:var is different)" in caplog.text


@pytest.mark.forked
def test_check_cached_input_either_none(caplog, pipen, infile1):
    proc_io_diff1 = Proc.from_proc(FileInputProcToDiff, input_data=[None])
    proc_io_diff2 = Proc.from_proc(
        FileInputProcToDiff, name="proc_io_diff1", input_data=[infile1]
    )
    pipen.set_starts(proc_io_diff1).run()

    caplog.clear()
    pipen.set_starts(proc_io_diff2).run()
    pipen.build_proc_relationships()
    assert (
        "Not cached (input in:file is different; "
        "it is <NoneType> in signature, but <MountedLocalPath> in data)" in caplog.text
    )


@pytest.mark.forked
def test_script_changed(caplog, pipen):
    pipen.set_starts(NormalProc).run()

    class NormalProc2(NormalProc):
        script = "echo something changed"

    caplog.clear()

    proc = Proc.from_proc(NormalProc2, name="NormalProc")
    pipen.set_starts(proc).run()
    pipen.build_proc_relationships()
    assert "Job script updated." in caplog.text


@pytest.mark.forked
def test_check_cached_script_file_newer(caplog, pipen, infile):

    proc_script_newer = Proc.from_proc(NormalProc, input_data=[(1, infile)])
    pipen.set_starts(proc_script_newer).run()

    script_file = proc_script_newer.workdir / "0" / "job.script"
    new_mtime = max(time.time(), script_file.stat().st_mtime) + 10
    os.utime(script_file, (new_mtime, new_mtime))
    pipen.set_starts(proc_script_newer).run()
    assert "Not cached (script file is newer" in caplog.text


@pytest.mark.forked
def test_check_cached_cache_false(caplog, pipen):
    proc = Proc.from_proc(SimpleProc, cache=False)
    pipen.set_starts(proc).run()
    assert "Not cached (proc.cache is False)" in caplog.text


@pytest.mark.forked
def test_check_cached_rc_ne_0(caplog, pipen):
    proc = Proc.from_proc(ErrorProc)
    pipen.set_starts(proc).run()

    pipen.set_starts(proc).run()
    assert "Not cached (job.rc != 0)" in caplog.text


@pytest.mark.forked
def test_check_cached_sigfile_notfound(caplog, pipen):
    proc = Proc.from_proc(SimpleProc, input_data=[1])
    # run to generate signature file
    pipen.set_starts(proc).run()

    sigfile = proc.workdir / "0" / "job.signature.toml"
    sigfile.unlink()
    pipen.set_starts(proc).run()
    assert sigfile.is_file()


@pytest.mark.forked
def test_check_cached_force_cache(caplog, pipen, infile):
    proc_script_newer2 = Proc.from_proc(NormalProc, input_data=[(1, infile)])
    proc_script_newer3 = Proc.from_proc(
        NormalProc,
        name="proc_script_newer2",
        input_data=[(1, infile)],
        cache="force",
    )
    pipen.set_starts(proc_script_newer2).run()
    caplog.clear()

    script_file = proc_script_newer2.workdir / "0" / "job.script"
    os.utime(script_file, (script_file.stat().st_mtime + 10,) * 2)
    pipen.set_starts(proc_script_newer3).run()
    assert "Cached jobs:" in caplog.text


@pytest.mark.forked
def test_check_cached_infile_newer(caplog, pipen, infile):
    proc_infile_newer = Proc.from_proc(MixedInputProc, input_data=[(1, infile)])
    pipen.set_starts(proc_infile_newer).run()

    caplog.clear()
    new_mtime = max(time.time(), infile.stat().st_mtime) + 10
    os.utime(infile, (new_mtime, new_mtime))
    pipen.set_starts(proc_infile_newer).run()
    assert "Not cached (Input file 'infile' is newer:" in caplog.text


@pytest.mark.forked
def test_check_cached_infile_none(caplog, pipen, infile):
    proc_infile_none = Proc.from_proc(MixedInputProc, input_data=[(1, None)])
    pipen.set_starts(proc_infile_none).run()

    caplog.clear()
    pipen.set_starts(proc_infile_none).run()
    assert "Cached jobs:" in caplog.text


@pytest.mark.forked
def test_check_cached_infiles_newer(caplog, pipen, infile):
    proc_infile_newer = Proc.from_proc(FileInputsProc, input_data=[[infile, infile]])
    pipen.set_starts(proc_infile_newer).run()

    caplog.clear()
    new_mtime = max(time.time(), infile.stat().st_mtime) + 10
    os.utime(infile, (new_mtime, new_mtime))
    # wait for 1 second to make sure the new mtime is different
    time.sleep(1)
    pipen.set_starts(proc_infile_newer).run()
    assert "Not cached (input in:files at index 0 is newer:" in caplog.text


@pytest.mark.forked
def test_check_cached_outfile_removed(caplog, pipen, infile):
    proc_outfile_removed = Proc.from_proc(FileInputProc, input_data=[infile])
    pipen.set_starts(proc_outfile_removed).run()
    caplog.clear()

    out_file = proc_outfile_removed.workdir / "0" / "output" / "infile"
    out_file.unlink()
    pipen.set_starts(proc_outfile_removed).run()
    assert "Not cached (output out:file was removed)" in caplog.text


@pytest.mark.forked
def test_metaout_was_dir(pipen):
    proc1 = Proc.from_proc(NormalProc)
    proc2 = Proc.from_proc(NormalProc, requires=proc1)  # noqa: F841
    # proc1's metadir/output will be directory
    pipen.set_starts(proc1).run()
    metaout = proc1.workdir / "0" / "output"
    assert not metaout.is_symlink()

    proc3 = Proc.from_proc(NormalProc, name="proc1")
    # clear previous output
    pipen.set_starts(proc3).run()
    assert metaout.is_symlink()
    metaout.unlink()


@pytest.mark.forked
def test_script_failed_to_render(pipen):
    proc = Proc.from_proc(ScriptRenderErrorProc, input_data=[1])
    with pytest.raises(TemplateRenderingError, match="script"):
        pipen.set_starts(proc).run()


@pytest.mark.forked
def test_output_failed_to_render(pipen):
    proc = Proc.from_proc(OutputRenderErrorProc, input_data=[1])
    with pytest.raises(TemplateRenderingError, match="output"):
        pipen.set_starts(proc).run()


@pytest.mark.forked
def test_output_no_name_type(pipen):
    proc = Proc.from_proc(OutputNoNameErrorProc, input_data=[1])
    with pytest.raises(ProcOutputNameError, match="output"):
        pipen.set_starts(proc).run()


@pytest.mark.forked
def test_output_wrong_type(pipen):
    proc = Proc.from_proc(OutputWrongTypeProc, input_data=[1])
    with pytest.raises(ProcOutputTypeError, match="output"):
        pipen.set_starts(proc).run()


@pytest.mark.forked
def test_output_abspath(pipen):
    proc = Proc.from_proc(OutputAbsPathProc, input_data=[1])
    with pytest.raises(ProcOutputValueError, match="output"):
        pipen.set_starts(proc).run()


@pytest.mark.forked
def test_job_log_limit(caplog, pipen):
    proc = Proc.from_proc(SimpleProc, input_data=[1] * 5)
    pipen.set_starts(proc).run()

    class proc2(proc):
        name = "proc"
        script = "echo 123"  # job script updated
        cache = False

    caplog.clear()
    pipen.set_starts(proc2).run()
    assert "showing similar logs" in caplog.text


@pytest.mark.forked
def test_dualpath_input(pipen, infile1, tmp_path):
    mounted_file = tmp_path / "infile"
    mounted_file.write_text("infile content")
    infile = SpecPath(infile1, mounted=mounted_file)
    proc = Proc.from_proc(FileInputProc, input_data=[infile])
    pipen.set_starts(proc).run()
    assert pipen.outdir.joinpath("proc", "infile").read_text() == "infile content"


@pytest.mark.forked
def test_dualpath_input_files(pipen, infile1):
    infile = SpecPath(infile1, mounted=infile1)
    proc = Proc.from_proc(FileInputsProc, input_data=[[infile, infile]])
    pipen.set_starts(proc).run()
    assert pipen.outdir.joinpath("proc", "infile1").read_text().strip() == "infile1"


@pytest.mark.forked
def test_input_files_wrong_data_type(pipen):
    proc = Proc.from_proc(FileInputsProc, input_data=[[1]])
    with pytest.raises(ProcInputTypeError):
        pipen.set_starts(proc).run()


@pytest.mark.forked
def test_cloudpath_input(pipen):
    proc = Proc.from_proc(FileInputProc, input_data=["gs://test-bucket/test.txt"])
    assert pipen.set_starts(proc).run() is False


@pytest.mark.forked
def test_cloudpath_input_files(pipen):
    proc = Proc.from_proc(
        FileInputsProc, input_data=[[f"{BUCKET}/pipen-test/channel/test1.txt"]]
    )
    pipen.set_starts(proc).run()
    assert pipen.outdir.joinpath("proc", "test1.txt").read_text().strip() == "test1.txt"


@pytest.mark.forked
def test_wrong_input_type(pipen):
    proc = Proc.from_proc(MixedInputProc, input_data=[(1, 1)])
    with pytest.raises(ProcInputTypeError):
        pipen.set_starts(proc).run()


@pytest.mark.forked
def test_wrong_input_type_for_files(pipen):
    proc = Proc.from_proc(FileInputsProc, input_data=[1])
    with pytest.raises(ProcInputTypeError):
        pipen.set_starts(proc).run()


@pytest.mark.forked
def test_output_flatten_default_single_job(pipen, tmp_path):
    """output_flatten=None for single-job export process → no index subdir"""
    infile = tmp_path / "testfile.txt"
    infile.write_text("test")
    proc = Proc.from_proc(
        FileInputProc, name="flatten_single", input_data=[infile]
    )
    pipen.set_starts(proc).run()
    # Default: single-job export → output_flatten computed as True (no subdir)
    assert pipen.outdir.joinpath("flatten_single", "testfile.txt").is_file()
    assert not pipen.outdir.joinpath("flatten_single", "0").exists()


@pytest.mark.forked
def test_output_flatten_default_multi_job(pipen, tmp_path):
    """output_flatten=None for multi-job export process → per-job index subdirs"""
    infile1 = tmp_path / "file1.txt"
    infile1.write_text("content1")
    infile2 = tmp_path / "file2.txt"
    infile2.write_text("content2")
    proc = Proc.from_proc(
        FileInputProc, name="flatten_multi", input_data=[infile1, infile2]
    )
    pipen.set_starts(proc).run()
    # Default: multi-job export → output_flatten computed as False (with subdirs)
    assert pipen.outdir.joinpath("flatten_multi", "0", "file1.txt").is_file()
    assert pipen.outdir.joinpath("flatten_multi", "1", "file2.txt").is_file()


@pytest.mark.forked
def test_output_flatten_true_multi_job(pipen, tmp_path):
    """output_flatten=True for multi-job: all outputs go directly in proc outdir"""
    infile1 = tmp_path / "file1.txt"
    infile1.write_text("content1")
    infile2 = tmp_path / "file2.txt"
    infile2.write_text("content2")
    proc = Proc.from_proc(
        FileInputProc,
        name="flatten_true",
        input_data=[infile1, infile2],
        output_flatten=True,
    )
    pipen.set_starts(proc).run()
    # output_flatten=True: no index subdirs, outputs go directly into proc outdir
    assert pipen.outdir.joinpath("flatten_true", "file1.txt").is_file()
    assert pipen.outdir.joinpath("flatten_true", "file2.txt").is_file()
    assert not pipen.outdir.joinpath("flatten_true", "0").exists()


@pytest.mark.forked
def test_output_flatten_false_single_job(pipen, tmp_path):
    """output_flatten=False for single-job process → index subdir even for single job"""
    infile = tmp_path / "single.txt"
    infile.write_text("test")
    proc = Proc.from_proc(
        FileInputProc,
        name="no_flatten_single",
        input_data=[infile],
        output_flatten=False,
    )
    pipen.set_starts(proc).run()
    # output_flatten=False: subdir is always created
    assert pipen.outdir.joinpath("no_flatten_single", "0", "single.txt").is_file()
    assert not pipen.outdir.joinpath("no_flatten_single", "single.txt").exists()


@pytest.mark.forked
def test_output_flatten_duplicate_warning(pipen):
    """Error raised when output_flatten=True and jobs produce duplicate paths"""
    proc = Proc.from_proc(
        FixedOutputFileProc,
        name="flatten_warn",
        input_data=[1, 2],
        output_flatten=True,
    )
    with pytest.raises(ProcOutputValueError):
        pipen.set_starts(proc).run()


def test_process_input_file_or_dir_error():
    with pytest.raises(ProcInputTypeError):
        _process_input_file_or_dir("a", "b", 1, index=1, proc_name="proc")

    with pytest.raises(ProcInputTypeError, match="too many"):
        _process_input_file_or_dir("a", "b", "v:w:x:y:z", index=1, proc_name="proc")


@pytest.mark.parametrize(
    "inval,expected",
    [
        ("/local/path", SpecPath("/local/path")),
        ("gs://bucket/path", SpecPath("gs://bucket/path")),
        ("/local/path1:/local/path2", SpecPath("/local/path1", mounted="/local/path2")),
        (
            "gs://bucket/path1:gs://bucket/path2",
            SpecPath("gs://bucket/path1", mounted="gs://bucket/path2"),
        ),
        (
            "/local/path:gs://bucket/path",
            SpecPath("/local/path", mounted="gs://bucket/path"),
        ),
    ],
)
def test_process_input_file_or_dir(inval, expected):
    expected = expected.mounted
    out = _process_input_file_or_dir("a", "b", inval, index=1, proc_name="proc")
    assert out == expected
    assert isinstance(out, MountedPath) or isinstance(out, CloudPath)
    assert out.spec == expected.spec


async def test_prepare_export_dir_specpath(tmp_path):
    """prepare() uses _export_dir as-is when it is already a SpecPath

    e.g. set by gbatch/container schedulers via init_proc()
    """
    workdir = SpecPath(tmp_path / "workdir")
    outdir = SpecPath(tmp_path / "outdir")
    # mimic what the scheduler does before submitting a job
    await (workdir / "0").a_mkdir(parents=True, exist_ok=True)

    job = Job(index=0, cmd=(), workdir=workdir)
    proc = MagicMock(
        export=True,
        _export_dir=outdir,
        output_flatten=True,
        script=None,
        output=None,
    )
    await job.prepare(proc)

    assert job.outdir is outdir
    assert await outdir.a_exists()


@pytest.mark.forked
def test_check_cached_input_var_with_percent(caplog, pipen):
    class VarInputProc(FileInputProcToDiff):
        input = "in:var"

    proc1 = Proc.from_proc(VarInputProc, input_data=["50%"])
    proc2 = Proc.from_proc(VarInputProc, name="proc1", input_data=["60%"])
    pipen.set_starts(proc1).run()

    caplog.clear()
    pipen.set_starts(proc2).run()
    assert "Not cached (input in:var is different)" in caplog.text
    assert "// -50%" in caplog.text
    assert "// +60%" in caplog.text
    assert "Failed to format log message" not in caplog.text


async def test_check_cached_dual_specpath_logs_spec(tmp_path, caplog):
    import logging
    from diot import Diot
    from pipen.utils import logger as pipen_logger

    workdir = SpecPath(tmp_path / "workdir")
    metadir = workdir / "0"
    await metadir.a_mkdir(parents=True, exist_ok=True)
    (tmp_path / "workdir" / "0" / "job.script").write_text("echo ok")

    in_spec = tmp_path / "spec_in.txt"
    in_mounted = tmp_path / "mounted_in.txt"
    in_spec.write_text("in")
    in_mounted.write_text("in")
    out_spec = tmp_path / "spec_out.txt"
    out_mounted = tmp_path / "mounted_out.txt"
    out_spec.write_text("out")
    out_mounted.write_text("out")

    job = Job(index=0, cmd=(), workdir=workdir)
    proc = MagicMock()
    proc.name = "dual_proc"
    proc.size = 1
    proc.dirsig = 0
    proc.pipeline.config.dirsig = 0
    proc.input.type = Diot({"in": "file"})
    proc.log = lambda level, msg, *args, logger=pipen_logger: Proc.log(
        proc, level, msg, *args, logger=logger
    )
    job.proc = proc
    job.__dict__["input"] = {
        "in": SpecPath(in_spec, mounted=in_mounted).mounted,
    }
    job._output_types = Diot({"out": "file"})
    job.output = {
        "out": SpecPath(out_spec, mounted=out_mounted).mounted,
    }

    old_in_spec = str(tmp_path / "old_spec_in.txt")
    old_out_spec = str(tmp_path / "old_spec_out.txt")
    sig_file = tmp_path / "workdir" / "0" / "job.signature.toml"

    # 1. Mismatched FILE input -> should log .spec, not mounted path
    sig = {
        "input": {"type": {"in": "file"}, "data": {"in": old_in_spec}},
        "output": {"type": {"out": "file"}, "data": {"out": str(out_spec)}},
        "ctime": time.time() + 100,
    }
    sig_file.write_text(Diot(sig).to_toml())
    with caplog.at_level(logging.DEBUG, logger=pipen_logger.logger.name):
        caplog.clear()
        assert not await job._check_cached()
    assert f"// -{old_in_spec}" in caplog.text
    assert f"// +{in_spec}" in caplog.text
    assert str(in_mounted) not in caplog.text

    # 2. Mismatched FILE output -> should log .spec, not mounted path
    sig["input"]["data"]["in"] = str(in_spec)
    sig["output"]["data"]["out"] = old_out_spec
    sig_file.write_text(Diot(sig).to_toml())
    with caplog.at_level(logging.DEBUG, logger=pipen_logger.logger.name):
        caplog.clear()
        assert not await job._check_cached()
    assert f"// -{old_out_spec}" in caplog.text
    assert f"// +{out_spec}" in caplog.text
    assert str(out_mounted) not in caplog.text


async def test_prepare_outdir_local_fast_paths(tmp_path):
    workdir = SpecPath(tmp_path / "workdir")
    metadir = workdir / "0"
    await metadir.a_mkdir(parents=True, exist_ok=True)
    outdir = SpecPath(tmp_path / "outdir")
    other_dir = tmp_path / "other_dir"
    other_dir.mkdir()

    # 1. outdir is a dead symlink -> unlinked and created as a real directory
    (tmp_path / "outdir").symlink_to(tmp_path / "nonexistent_target")
    job = Job(index=0, cmd=(), workdir=workdir)
    job.outdir = outdir
    await job.prepare_outdir()
    assert (tmp_path / "outdir").is_dir()
    assert not (tmp_path / "outdir").is_symlink()

    metaout = tmp_path / "workdir" / "0" / "output"
    assert metaout.is_symlink()
    assert os.readlink(metaout) == str(tmp_path / "outdir")

    # 2. metaout is already a symlink to outdir -> kept intact (same inode)
    ino_before = os.lstat(metaout).st_ino
    await job.prepare_outdir()
    assert os.lstat(metaout).st_ino == ino_before
    assert os.readlink(metaout) == str(tmp_path / "outdir")

    # 3. metaout points to a different dir -> replaced with symlink to outdir
    metaout.unlink()
    metaout.symlink_to(other_dir)
    await job.prepare_outdir()
    assert metaout.is_symlink()
    assert os.readlink(metaout) == str(tmp_path / "outdir")

    # 4. metaout is a regular file -> unlinked and replaced with symlink to outdir
    metaout.unlink()
    metaout.write_text("stale file")
    await job.prepare_outdir()
    assert metaout.is_symlink()
    assert os.readlink(metaout) == str(tmp_path / "outdir")


async def test_check_cached_signature_dict_and_none_roundtrip(tmp_path):
    from diot import Diot

    workdir = SpecPath(tmp_path / "workdir")
    metadir = workdir / "0"
    await metadir.a_mkdir(parents=True, exist_ok=True)
    (tmp_path / "workdir" / "0" / "job.script").write_text("echo ok")
    out_file = tmp_path / "out.txt"
    out_file.write_text("done")

    job = Job(index=0, cmd=(), workdir=workdir)
    proc = MagicMock()
    proc.name = "roundtrip_proc"
    proc.size = 1
    proc.dirsig = 0
    proc.pipeline.config.dirsig = 0
    proc.input.type = Diot({"v": "var", "f": "file"})
    job.proc = proc
    job.__dict__["input"] = {"v": "hello", "f": None}
    job._output_types = Diot({"o": "file"})
    job.output = {"o": SpecPath(out_file).mounted}

    await job.cache()
    assert await job._check_cached() is True
