import os
import pytest

import pandas
from pipen import Proc
from pipen.exceptions import (
    ProcInputKeyError,
    ProcInputTypeError,
    ProcScriptFileNotFound,
    PipenOrProcNameError,
)
from datar.dplyr import mutate
from .helpers import (  # noqa: F401
    In2Out1Proc,
    NoInputProc,
    NormalProc,
    DirOutputEmptyProc,
    FileInputProc,
    RelPathScriptProc,
    ScriptNotExistsProc,
    ScriptRenderErrorProc,
    SimpleProc,
    InputTypeUnsupportedProc,
    pipen,
)


@pytest.mark.forked
def test_more_nexts(pipen):
    proc1 = Proc.from_proc(NormalProc)
    Proc.from_proc(NormalProc, "proc2", requires=proc1)
    Proc.from_proc(NormalProc, "proc3", requires=proc1)
    ret = pipen.set_starts(proc1).run()
    assert ret


@pytest.mark.forked
def test_proc_no_input(pipen):
    with pytest.raises(ProcInputKeyError):
        pipen.set_starts(NoInputProc).run()


@pytest.mark.forked
def test_unsupported_input_type(pipen):
    with pytest.raises(ProcInputTypeError):
        pipen.set_starts(InputTypeUnsupportedProc).run()


@pytest.mark.forked
def test_proc_with_input_data(pipen):
    proc = Proc.from_proc(NormalProc, input_data=[1])
    pipen.set_starts(proc).run()
    assert proc.output_data.equals(pandas.DataFrame({"output": ["1"]}))


@pytest.mark.forked
def test_proc_with_empty_dir_output(pipen):
    proc = Proc.from_proc(DirOutputEmptyProc, input_data=["data"])
    pipen.set_starts(proc).run()

    joberrfile = proc.workdir / "0" / "job.stderr"
    with open(joberrfile, "r") as f:
        errtxt = f.read()
    assert "Output dir 'outfile' is not generated or is empty" in errtxt


@pytest.mark.forked
def test_proc_with_symlink_input(pipen, tmp_path):
    infile_orig = tmp_path / "a.txt"
    infile_orig.write_text("1")
    infile_symlink = tmp_path / "b.txt"
    infile_symlink.symlink_to(infile_orig)
    proc = Proc.from_proc(FileInputProc, input_data=[infile_symlink])
    pipen.set_starts(proc).run()
    outfile = proc.output_data["out"].iloc[0]
    assert outfile.name == "b.txt"


@pytest.mark.forked
def test_proc_with_input_callable(pipen):
    proc = Proc.from_proc(NormalProc, input_data=[1])
    proc2 = Proc.from_proc(
        NormalProc, requires=proc, input_data=lambda ch: ch >> mutate(output=2)
    )
    pipen.set_starts(proc).run()
    assert proc2.output_data.equals(pandas.DataFrame({"output": ["2"]}))


@pytest.mark.forked
def test_proc_with_input_callable_construct(pipen):
    proc = Proc.from_proc(NormalProc, input_data=[1])

    class proc2(NormalProc):
        requires = proc
        input_data = lambda ch: "x"  # noqa: E731

    pipen.set_starts(proc).run()
    assert proc2.output_data.equals(
        pandas.DataFrame({"output": ["x"]})
    )


@pytest.mark.forked
def test_ignore_input_data_of_start_proc(caplog, pipen):
    proc = Proc.from_proc(NormalProc, input_data=[1])
    proc2 = Proc.from_proc(NormalProc, requires=proc, input_data=[2])
    pipen.set_starts(proc).run()
    assert "Ignoring input data" in caplog.text
    assert proc2.output_data.equals(pandas.DataFrame({"output": ["1"]}))


@pytest.mark.forked
def test_proc_wasted_input_columns(caplog, pipen):
    proc1 = Proc.from_proc(NormalProc, input_data=[1])
    proc2 = Proc.from_proc(NormalProc, input_data=[1])
    proc3 = Proc.from_proc(NormalProc, requires=[proc1, proc2])  # noqa: F841
    pipen.set_starts(proc1, proc2).run()
    assert "Wasted 1 column" in caplog.text


@pytest.mark.forked
def test_proc_not_enough_input_columns(caplog, pipen):
    proc1 = Proc.from_proc(NormalProc, input_data=[1])
    proc2 = Proc.from_proc(In2Out1Proc, requires=proc1)
    pipen.set_starts(proc1).run()
    assert "No data column for input: ['in2'], using None" in caplog.text
    assert proc2.output_data.equals(pandas.DataFrame({"out": ["1_None"]}))


@pytest.mark.forked
def test_proc_relative_path_script(pipen):
    pipen.set_starts(RelPathScriptProc).run()
    script = RelPathScriptProc().script.render()
    assert "AbCdEf" in script


@pytest.mark.forked
def test_script_file_exists(pipen):
    with pytest.raises(ProcScriptFileNotFound):
        pipen.set_starts(ScriptNotExistsProc).run()


@pytest.mark.forked
def test_cached_run(caplog, pipen):
    NormalProc.nexts = []
    # force uncache NormalProc
    # shutil.rmtree(pipen.config.workdir)
    ret = pipen.set_start(NormalProc).run()
    assert ret

    # trigger caching
    ret = pipen.set_start(NormalProc).run()
    assert ret

    assert caplog.text.count("Cached jobs:") == 1


@pytest.mark.forked
def test_proc_log_format_error(pipen):
    proc = SimpleProc(pipen)
    with pytest.raises(ValueError):
        proc.log("error", "This is an error log with %")


@pytest.mark.forked
async def test_proc_run_cleans_up_tasks_on_prepare_error(pipen):
    import asyncio
    from pipen import plugin
    from pipen.exceptions import TemplateRenderingError
    from pipen.scheduler import LocalScheduler

    cleaned_up = False
    shutdown_called = False

    class TrackingScheduler(LocalScheduler):
        async def cleanup(self):
            nonlocal cleaned_up
            cleaned_up = True
            await super().cleanup()

    @plugin.register
    class ShutdownTracker:
        @plugin.impl
        def on_proc_shutdown(proc, sig):
            nonlocal shutdown_called
            shutdown_called = True

    proc = Proc.from_proc(
        ScriptRenderErrorProc,
        input_data=[1],
        scheduler=TrackingScheduler,
    )
    with pytest.raises(TemplateRenderingError, match="script"):
        await pipen.set_starts(proc).async_run()

    assert cleaned_up
    assert not shutdown_called
    assert [
        t for t in asyncio.all_tasks() if t is not asyncio.current_task()
    ] == []


@pytest.mark.forked
async def test_proc_run_cancels_sibling_prepare_batches(pipen):
    import asyncio
    from pipen.exceptions import TemplateRenderingError

    sibling_started = asyncio.Event()
    never = asyncio.Event()
    first_batch = True
    sibling_resumed = False
    sibling_cancelled = False

    class SiblingCancelProc(SimpleProc):
        async def _prepare_jobs_in_batch(self, indexes):
            nonlocal first_batch, sibling_resumed, sibling_cancelled
            if first_batch:
                first_batch = False
                # Wait until the sibling batch is suspended in its await, so
                # the failure and the cancellation are deterministic.
                await sibling_started.wait()
                raise TemplateRenderingError("boom in batch")

            sibling_started.set()
            try:
                await never.wait()
            except asyncio.CancelledError:
                sibling_cancelled = True
                raise
            sibling_resumed = True
            return []

    proc = Proc.from_proc(
        SiblingCancelProc,
        input_data=[1, 2, 3, 4],
        submission_batch=2,
    )
    with pytest.raises(TemplateRenderingError, match="boom in batch"):
        await pipen.set_starts(proc).async_run()

    assert sibling_cancelled
    assert not sibling_resumed
    assert [
        t for t in asyncio.all_tasks() if t is not asyncio.current_task()
    ] == []


@pytest.mark.forked
async def test_proc_run_cleans_up_scheduler_on_proc_start_error(pipen):
    import asyncio
    from simplug import ResultError
    from pipen import plugin
    from pipen.scheduler import LocalScheduler

    cleaned_up = False

    class TrackingScheduler(LocalScheduler):
        async def cleanup(self):
            nonlocal cleaned_up
            cleaned_up = True
            await super().cleanup()

    @plugin.register
    class FailingStartPlugin:
        @plugin.impl
        async def on_proc_start(proc):
            raise RuntimeError("boom in on_proc_start")

    proc = Proc.from_proc(
        SimpleProc,
        input_data=[1],
        scheduler=TrackingScheduler,
    )
    with pytest.raises(ResultError) as excinfo:
        await pipen.set_starts(proc).async_run()

    assert isinstance(excinfo.value.__cause__, RuntimeError)
    assert cleaned_up
    assert [
        t for t in asyncio.all_tasks() if t is not asyncio.current_task()
    ] == []


@pytest.mark.forked
async def test_proc_run_preserves_original_error_when_cleanup_fails(pipen):
    from simplug import ResultError
    from pipen.exceptions import TemplateRenderingError
    from pipen.scheduler import LocalScheduler

    class FailingCleanupScheduler(LocalScheduler):
        async def cleanup(self):
            raise RuntimeError("TEARDOWN")

    class PrepareErrorProc(SimpleProc):
        async def _prepare_jobs_in_batch(self, indexes):
            raise TemplateRenderingError("ORIGINAL")

    proc = Proc.from_proc(
        PrepareErrorProc,
        input_data=[1],
        scheduler=FailingCleanupScheduler,
    )
    with pytest.raises(BaseException) as excinfo:
        await pipen.set_starts(proc).async_run()

    exc = excinfo.value
    if isinstance(exc, ResultError):
        exc = exc.__cause__
    assert isinstance(exc, TemplateRenderingError)
    assert "ORIGINAL" in str(exc)
    assert not isinstance(exc, RuntimeError)


def test_proc_repr():
    assert repr(SimpleProc) == "<Proc:SimpleProc>"


def test_from_proc_no_name():
    procs = [None]
    with pytest.raises(PipenOrProcNameError):
        procs[0] = Proc.from_proc(SimpleProc)


def test_from_proc():
    proc = Proc.from_proc(
        SimpleProc,
        name="new_proc",
        desc="new desc",
        envs={"a": 1},
        cache=True,
        forks=2,
        output_flatten=True,
        plugin_opts={"p": 1},
        scheduler="sge",
        scheduler_opts={"s": 1},
        error_strategy="retry",
        num_retries=10,
        submission_batch=3,
    )
    assert proc.name == "new_proc"
    assert proc.desc == "new desc"
    assert proc.envs == {"a": 1}
    assert proc.cache
    assert proc.forks == 2
    assert proc.output_flatten is True
    assert proc.plugin_opts == {"p": 1}
    assert proc.scheduler == "sge"
    assert proc.scheduler_opts == {"s": 1}
    assert proc.error_strategy == "retry"
    assert proc.num_retries == 10
    assert proc.submission_batch == 3


def test_from_proc_output_flatten_false():
    proc = Proc.from_proc(
        SimpleProc, name="proc_output_flatten_false", output_flatten=False
    )
    assert proc.output_flatten is False


def test_from_proc_output_flatten_default():
    proc = Proc.from_proc(SimpleProc, name="proc_output_flatten_default")
    # output_flatten=None means it will be computed at runtime
    assert proc.output_flatten is None


def test_proc_is_singleton(pipen):
    pipen.workdir = ".pipen/"
    os.makedirs(pipen.workdir, exist_ok=True)
    p1 = SimpleProc(pipen)
    p2 = SimpleProc(pipen)
    assert p1 is p2


def test_invalid_name():
    with pytest.raises(PipenOrProcNameError):
        Proc.from_proc(SimpleProc, name="a b")


def test_inherit_proc_envs():
    class Proc1_1(Proc):
        envs_depth = 1
        envs = {"a": {"b": 1, "c": 2}}

    class Proc2(Proc1_1):
        envs = {"a": {"b": 2}}

    class Proc1_2(Proc):
        envs_depth = 2
        envs = {"a": {"b": 1, "c": 2}}

    class Proc3(Proc1_2):
        envs_depth = 2
        envs = {"a": {"b": 3}}

    class Proc1_3(Proc):
        envs_depth = 3
        envs = {"a": {"b": 1, "c": 2}}

    class Proc4(Proc1_3):
        envs = {"a": {"b": 4}}

    Proc5 = Proc.from_proc(Proc1_3, envs={"a": {"b": 5}})

    assert Proc5.envs == {"a": {"b": 5, "c": 2}}
    assert Proc4.envs == {"a": {"b": 4, "c": 2}}
    assert Proc3.envs == {"a": {"b": 3, "c": 2}}
    assert Proc2.envs == {"a": {"b": 2}}
    assert Proc1_1.envs == {"a": {"b": 1, "c": 2}}
    assert Proc1_2.envs == {"a": {"b": 1, "c": 2}}
    assert Proc1_3.envs == {"a": {"b": 1, "c": 2}}
