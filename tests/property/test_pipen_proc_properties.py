"""Property tests for Pipen/Proc lifecycle invariants."""
from __future__ import annotations

import asyncio
import logging
import re
from copy import deepcopy
from types import SimpleNamespace

import pandas
import pytest
from hypothesis import given, settings, strategies as st
from panpath import PanPath
from xqute.path import SpecPath

from pipen import Pipen, Proc, ProcGroup, plugin
from pipen.exceptions import PipenOrProcNameError, ProcDependencyError
from pipen.job import Job
from pipen.template import TemplateLiquid


_valid_name = st.text(
    alphabet="abcXYZ09._-", min_size=1, max_size=8
).filter(lambda s: re.match(r"^[\w.-]+$", s) is not None)


def _fresh_proc(class_name="TProc", **attrs):
    return type(class_name, (Proc,), attrs)


@settings(max_examples=50, deadline=None, database=None)
@given(
    data=st.one_of(
        st.none(),
        st.text(alphabet="abc-_é ", max_size=6),
        st.binary(max_size=8),
        st.lists(st.integers(-3, 3), max_size=4),
        st.integers(-9, 9),
    )
)
def test_set_data_wraps_str_and_bytes(data):
    """set_data stores strings/bytes as a single-row list, other data unchanged."""
    proc = _fresh_proc("SetDataProc", input="in")
    pipe = Pipen(name="set_data_pipe", plugins=[])
    try:
        pipe.set_starts(proc).set_data(data)
        expected = [data] if isinstance(data, (str, bytes)) else data
        assert proc.input_data == expected
    finally:
        pipe.plugin_context.__exit__(None, None, None)


@settings(max_examples=50, deadline=None, database=None)
@given(
    names=st.lists(
        st.text(alphabet="abcXYZ09_-", min_size=1, max_size=6).filter(
            lambda s: re.match(r"^[\w.-]+$", s) is not None
        ),
        min_size=1,
        max_size=4,
        unique=True,
    )
)
def test_set_starts_validation_and_nesting(names):
    """set_starts flattens nested sequences, preserves order and rejects bad/duplicate starts."""
    procs = [_fresh_proc(name, input="in") for name in names]
    pipe = Pipen("set_starts_pipe", plugins=[])
    try:
        # Nested tuples/lists are flattened into starts in order
        nested = []
        for i, proc in enumerate(procs):
            nested.append((proc,) if i % 2 else [proc])
        pipe.set_starts(*nested)
        assert pipe.starts == procs

        # clear=False appends new starts
        extra = _fresh_proc("ExtraStartProc", input="in")
        pipe.set_starts(extra, clear=False)
        assert pipe.starts == procs + [extra]

        # Duplicate start is rejected
        with pytest.raises(ProcDependencyError):
            pipe.set_starts(procs[0], clear=False)

        # Wrong type is rejected with ProcDependencyError
        with pytest.raises(ProcDependencyError, match="not a subclass"):
            pipe.set_starts(1)
        with pytest.raises(ProcDependencyError, match="not a subclass"):
            pipe.set_starts(lambda: 1)
    finally:
        pipe.plugin_context.__exit__(None, None, None)


@settings(max_examples=50, deadline=None, database=None)
@given(
    parent_name=_valid_name,
    child_name=st.text(alphabet="abcXYZ09._-", min_size=1, max_size=8).filter(
        lambda s: re.match(r"^[\w.-]+$", s) is not None
    ),
    explicit_name=_valid_name,
)
def test_proc_name_resolution(parent_name, child_name, explicit_name):
    """Proc name resolution uses class name when inherited, keeps explicit names."""
    Parent = type("NameParent", (Proc,), {"name": parent_name})
    assert Parent.name == parent_name

    # Subclass inheriting parent's name gets its own class name
    Child = type(child_name, (Parent,), {})
    assert Child.name == child_name
    assert Parent.name == parent_name

    # A subclass explicitly setting a (even equal) name keeps it
    ChildExplicit = type(child_name + "Exp", (Parent,), {"name": explicit_name})
    assert ChildExplicit.name == explicit_name
    ChildSame = type(child_name + "Same", (Parent,), {"name": parent_name})
    assert ChildSame.name == parent_name

    # Invalid names raise PipenOrProcNameError
    for bad in ("has space", "a/b", ""):
        with pytest.raises(PipenOrProcNameError):
            type("BadNameProc", (Proc,), {"name": bad})


@settings(max_examples=50, deadline=None, database=None)
@given(
    base_val=st.one_of(st.integers(-9, 9), st.text(alphabet="ab-é", max_size=4)),
    child_val=st.one_of(st.integers(-9, 9), st.text(alphabet="xy-é", max_size=4)),
)
def test_proc_subclass_option_inheritance(base_val, child_val):
    """Subclassing merges envs/plugin_opts/scheduler_opts and clears nexts."""
    Parent = type(
        "OptParent",
        (Proc,),
        {
            "input": "in",
            "envs": {"nested": {"a": 1, "keep": base_val}, "top": base_val},
            "plugin_opts": {
                "items": [{"a": 1, "keep": base_val}, {"b": 2}],
                "d": {"x": base_val, "p": 1},
            },
            "scheduler_opts": {
                "items": [{"s": base_val}, {"t": 2}],
                "d": {"u": 1},
            },
        },
    )
    Child = type(
        "OptChild",
        (Parent,),
        {
            "input": "in",
            "envs": {"nested": {"b": child_val, "new": 1}, "child": child_val},
            "plugin_opts": {
                "items": [{"a": 9, "new": child_val}, {"c": 3}, {"extra": 4}],
                "d": {"y": child_val},
                "extra": child_val,
            },
            "scheduler_opts": {
                "items": [{"s": child_val}, {"u": 3}, {"extra": 4}],
                "d": {"v": child_val},
                "extra": child_val,
            },
        },
    )

    # envs merge recursively and are exposed as a Diot (attribute access)
    assert Child.envs.nested["a"] == 1
    assert Child.envs["nested"]["a"] == 1
    assert Child.envs["nested"]["keep"] == base_val
    assert Child.envs["nested"]["b"] == child_val
    assert Child.envs["nested"]["new"] == 1
    assert Child.envs["top"] == base_val
    assert Child.envs["child"] == child_val

    # try_list merges dicts inside lists and keeps unspecified entries
    assert Child.plugin_opts["items"][0] == {
        "a": 9,
        "keep": base_val,
        "new": child_val,
    }
    assert Child.plugin_opts["items"][1] == {"b": 2, "c": 3}
    assert Child.plugin_opts["items"][2] == {"extra": 4}
    assert Child.plugin_opts["d"] == {"x": base_val, "p": 1, "y": child_val}
    assert Child.plugin_opts["extra"] == child_val

    assert Child.scheduler_opts["items"][0] == {"s": child_val}
    assert Child.scheduler_opts["items"][1] == {"t": 2, "u": 3}
    assert Child.scheduler_opts["items"][2] == {"extra": 4}
    assert Child.scheduler_opts["d"] == {"u": 1, "v": child_val}
    assert Child.scheduler_opts["extra"] == child_val

    # nexts are not inherited by subclasses
    assert Child.nexts == []
    assert Parent.nexts in (None, [])


@settings(max_examples=50, deadline=None, database=None)
@given(
    samples=st.lists(
        st.tuples(
            st.integers(0, 40),
            st.fixed_dictionaries(
                {
                    "a": st.one_of(
                        st.integers(-9, 9), st.text(alphabet="xy-é", max_size=3)
                    ),
                    "b": st.one_of(st.booleans(), st.integers(-5, 5)),
                }
            ),
        ),
        min_size=2,
        max_size=6,
        unique_by=lambda pair: pair[0],
    )
)
def test_proc_gc_output_sorted_by_index(samples):
    """Proc.gc stores output_data rows sorted by job index, not completion order."""
    by_index = dict(samples)
    order = list(reversed(sorted(by_index)))
    KProc = type("GcProc", (Proc,), {})
    inst = object.__new__(KProc)
    inst.jobs = [SimpleNamespace(index=i, output=by_index[i]) for i in order]
    inst.xqute = SimpleNamespace(jobs=list(inst.jobs))
    inst.pbar = SimpleNamespace()
    inst._duplicate_fields_check = {}
    inst.gc()
    expected_rows = [by_index[i] for i in sorted(by_index)]
    got_rows = KProc.output_data.to_dict("records")
    assert got_rows == expected_rows

@settings(max_examples=50, deadline=None, database=None)
@given(
    index=st.integers(0, 40),
    extra=st.integers(2, 40),
    jobs_len=st.sampled_from([0, 1, 2, 7]),
)
def test_job_log_indicator_uses_proc_size(index, extra, jobs_len):
    """Job.log indicator width/length depends on proc.size, not len(proc.jobs)."""
    size = index + extra  # at least 2
    captured = []

    class FakeProc:
        def __init__(self):
            self.size = size
            self.jobs = [None] * jobs_len

        def log(self, level, msg, *args, **kwargs):
            captured.append(msg)

    fake_proc = FakeProc()
    fake_job = SimpleNamespace(index=index, proc=fake_proc)
    Job.log(
        fake_job,
        "info",
        "payload %s",
        "x",
        limit=index + size + 5,
        logger=object(),
    )
    want_indicator = f"[{str(index).zfill(len(str(size - 1)))}/{size - 1}] "
    assert captured == [want_indicator + "payload %s"]

    # size == 1 has no indicator, regardless of len(jobs)
    FakeProcOne = type("FakeProcOne", (FakeProc,), {})
    one = FakeProcOne()
    one.size = 1
    one.jobs = [None, None]
    captured.clear()
    Job.log(
        SimpleNamespace(index=0, proc=one),
        "info",
        "single",
        limit=10,
        logger=object(),
    )
    assert captured == ["single"]


class _CaptureLogger:
    def __init__(self):
        self.messages = []

    def log(self, level, fmt, *args):
        self.messages.append(fmt % args if args else fmt)


@settings(max_examples=50, deadline=None, database=None)
@given(
    msg=st.sampled_from(
        ["%", "100%", "%s %s", "%d", "plain %q", "ünicode %", "a %(x)s b", "%s", "%r %s"]
    ),
    args=st.lists(
        st.one_of(st.integers(-5, 5), st.text(max_size=3), st.none()),
        max_size=3,
    ),
)
def test_proc_log_format_error_handling(msg, args):
    """Malformed log formats raise the same error type with an informative message."""
    proc = object.__new__(_fresh_proc("LogFormatProc"))
    logger = _CaptureLogger()
    try:
        formatted = msg % tuple(args)
        expected = None
    except (ValueError, TypeError) as exc:
        expected = exc
    if expected is not None:
        with pytest.raises(type(expected)) as ei:
            proc.log("info", msg, *args, logger=logger)
        assert type(ei.value) is type(expected)
        assert ei.value.__cause__ is None
        assert ei.value.__suppress_context__ is True
        text = str(ei.value)
        assert "Failed to format log message" in text
        assert repr(msg) in text
        assert repr(tuple(args)) in text
        assert logger.messages == []
    else:
        proc.log("info", msg, *args, logger=logger)
        assert logger.messages == [f"[cyan]{proc.name}:[/cyan] {formatted}"]


class JobHookRecorder:
    name = "job_hook_recorder_prop"

    def __init__(self):
        self.seen = []

    @plugin.impl
    async def on_job_init(self, job):
        self.seen.append(
            {
                "output": dict(job.output) if job.output is not None else None,
                "cmd": tuple(job.cmd),
            }
        )


def test_job_prepare_no_script_calls_hook_with_output(tmp_path):
    """Job.prepare computes output and invokes on_job_init even without a script."""
    rec = JobHookRecorder()
    pipe = Pipen(
        name="job_prep_pipe",
        workdir=PanPath(tmp_path) / ".pipen",
        outdir=PanPath(tmp_path) / "out",
        plugins=[rec],
    )
    try:
        PrepProc = _fresh_proc("PrepProc")
        proc = object.__new__(PrepProc)
        proc.name = "PrepProc"
        proc.export = False
        proc.script = None
        proc.output = [TemplateLiquid("out:var:{{ job.index }}")]
        proc.envs = {}
        proc.input = SimpleNamespace(
            data=pandas.DataFrame([{"a": "v"}]),
            type={"a": "var"},
        )
        proc.pbar = SimpleNamespace(update_job_inited=lambda: None)
        workdir_spec = SpecPath(PanPath(tmp_path) / "work")
        job = Job(0, "", workdir_spec)
        asyncio.run(job.prepare(proc))
        assert dict(job.output) == {"out": "0"}
        assert tuple(job.cmd) == ("true",)
        assert rec.seen == [{"output": {"out": "0"}, "cmd": ("true",)}]
    finally:
        pipe.plugin_context.__exit__(None, None, None)


class SetupRecorderPlugin:
    name = "setup_recorder_prop"

    def __init__(self):
        self.calls = []

    @plugin.impl
    def on_setup(self, pipen):
        self.calls.append(pipen)


def test_pipen_setup_hook_runs_once_for_subclass_and_base():
    """Pipen.SETUP is global so on_setup fires once across subclass and base instances."""
    old_setup = Pipen.SETUP
    Pipen.SETUP = False
    rec = SetupRecorderPlugin()
    sub = None
    base = None
    try:
        SubPipen = type("SubSetupPipe", (Pipen,), {})
        sub = SubPipen(name="setup_sub_pipe", plugins=[rec])
        assert len(rec.calls) == 1
        assert rec.calls[0] is sub
        assert Pipen.SETUP is True
        base = Pipen(name="setup_base_pipe", plugins=[rec])
        assert len(rec.calls) == 1
        assert rec.calls[0] is sub
        assert Pipen.SETUP is True
    finally:
        if base is not None:
            base.plugin_context.__exit__(None, None, None)
        if sub is not None:
            sub.plugin_context.__exit__(None, None, None)
        Pipen.SETUP = old_setup


@settings(max_examples=50, deadline=None, database=None)
@given(
    names=st.lists(
        st.from_regex(r"[A-Za-z][A-Za-z0-9_]{0,5}", fullmatch=True).filter(
            lambda s: s not in ProcGroup.PRESERVED
        ),
        min_size=1,
        max_size=4,
        unique=True,
    )
)
def test_procgroup_add_proc_no_duplicate_starts(names):
    """Adding the same Proc twice to a ProcGroup does not duplicate it in starts."""
    PG = type("PGProp", (ProcGroup,), {})
    pg = PG()
    procs = [type(name, (Proc,), {}) for name in names]
    for proc in procs:
        pg.add_proc(proc)
        pg.add_proc(proc)  # repeat addition
        assert proc.__meta__["procgroup"] is pg
        assert pg.procs[proc.name] is proc
    assert pg.starts == procs
    assert len(pg.starts) == len(procs)

    # Processes with requires are not starts, and reserved names are rejected
    req = type("PGReqProc", (Proc,), {"requires": [procs[0]]})
    pg.add_proc(req)
    assert req not in pg.starts
    assert pg.procs[req.name] is req

    reserved = type("PGReservedProc", (Proc,), {"name": "opts"})
    with pytest.raises(ValueError):
        pg.add_proc(reserved)

    # Methods decorated with add_proc are allowed to return None
    def maybe_proc(self):
        return None

    PGNone = type(
        "PGPropNone", (ProcGroup,), {"maybe_proc": ProcGroup.add_proc(maybe_proc)}
    )
    pg_none = PGNone()
    assert pg_none.maybe_proc is None
    assert pg_none.starts == []


def test_template_engine_exception_name_and_lookup():
    """WrongTemplateEngineTypeError is spelled correctly and unknown engines error."""
    from pipen.exceptions import NoSuchTemplateEngineError, WrongTemplateEngineTypeError
    from pipen.template import get_template_engine

    assert WrongTemplateEngineTypeError.__name__ == "WrongTemplateEngineTypeError"
    with pytest.raises(NoSuchTemplateEngineError):
        get_template_engine("no-such-template-engine-xyz")
