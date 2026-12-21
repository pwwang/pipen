"""Provides the process class: Proc"""
# pyright: reportAttributeAccessIssue=false
# pyright: reportArgumentType=false
# pyright: reportOptionalMemberAccess=false
# pyright: reportOptionalSubscript=false
# pyright: reportOptionalCall=false
# pyright: reportGeneralTypeIssues=false
from __future__ import annotations

import inspect
import logging
from abc import ABC, ABCMeta
from contextlib import suppress
from functools import cached_property
from typing import (
    Any,
    Dict,
    List,
    Mapping,
    Sequence,
    Type,
    TYPE_CHECKING,
)

from diot import Diot
from panpath import PanPath

from .defaults import ProcInputType
from .exceptions import (
    ProcInputKeyError,
    ProcInputTypeError,
    ProcScriptFileNotFound,
    PipenOrProcNameError,
)
from .pluginmgr import plugin
from .utils import (
    brief_list,
    copy_dict,
    desc_from_docstring,
    get_logpanel_width,
    ignore_firstline_dedent,
    is_subclass,
    is_valid_name,
    log_rich_renderable,
    logger,
    make_df_colnames_unique_inplace,
    strsplit,
    update_dict,
    get_shebang,
    get_base,
)

if TYPE_CHECKING:  # pragma: no cover
    import asyncio  # noqa: F401
    from pathlib import Path
    from xqute import Xqute
    from .pipen import Pipen
    from .scheduler import Scheduler
    from .progressbar import ProcPBar
    from .template import Template


class ProcMeta(ABCMeta):
    """Meta class for Proc"""

    _INSTANCES: Dict[Type, Proc] = {}

    def __repr__(cls) -> str:
        """Representation for the Proc subclasses"""
        return f"<Proc:{cls.name}>"

    def __setattr__(cls, name: str, value: Any) -> None:
        if name == "requires":
            value = cls._compute_requires(value)
        return super().__setattr__(name, value)

    def __call__(cls, *args: Any, **kwds: Any) -> Proc:
        """Make sure Proc subclasses are singletons

        Args:
            *args: and
            **kwds: Arguments for the constructor

        Returns:
            The Proc instance
        """
        if cls not in cls._INSTANCES:
            cls._INSTANCES[cls] = super().__call__(*args, **kwds)

        return cls._INSTANCES[cls]


class Proc(ABC, metaclass=ProcMeta):
    """The abstract class for processes.

    It's an abstract class. You can't instantise a process using it directly.
    You have to subclass it. The subclass itself can be used as a process
    directly.

    Each subclass is a singleton, so to intantise a new process, each subclass
    an existing `Proc` subclass, or use `Proc.from_proc()`.

    Never use the constructor directly. The Proc is designed
    as a singleton class, and is instansiated internally.

    Attributes:
        name: The name of the process. Will use the class name by default.
        desc: The description of the process. Will use the summary from
            the docstring by default.
        envs: The arguments that are job-independent, useful for common options
            across jobs.
        envs_depth: How deep to update the envs when subclassed.
        cache: Should we detect whether the jobs are cached?
        dirsig: When checking the signature for caching, whether should we walk
            through the content of the directory? This is sometimes
            time-consuming if the directory is big.
        export: When True, the results will be exported to `<pipeline.outdir>`
            Defaults to None, meaning only end processes will export.
            You can set it to True/False to enable or disable exporting
            for processes
        error_strategy: How to deal with the errors
            - retry, ignore, halt
            - halt to halt the whole pipeline, no submitting new jobs
        num_retries: How many times to retry to jobs once error occurs
        template: Define the template engine to use.
            This could be either a template engine or a dict with key `engine`
            indicating the template engine and the rest the arguments passed
            to the constructor of the `pipen.template.Template` object.
            The template engine could be either the name of the engine,
            currently jinja2 and liquidpy are supported, or a subclass of
            `pipen.template.Template`.
            You can subclass `pipen.template.Template` to use your own template
            engine.
        forks: How many jobs to run simultaneously?
        input: The keys for the input channel
        input_data: The input data (will be computed for dependent processes)
        lang: The language for the script to run. Should be the path to the
            interpreter if `lang` is not in `$PATH`.
        order: The execution order for this process. The bigger the number
            is, the later the process will be executed. Default: 0.
            Note that the dependent processes will always be executed first.
            This doesn't work for start processes either, whose orders are
            determined by `Pipen.set_starts()`
        output: The output keys for the output channel
            (the data will be computed)
        output_flatten: Whether to flatten the output when saving to the output
            directory. Normally, the output will be saved in a subdirectory named
            after the job index (e.g. `<outdir>/0`, `<outdir>/1`, etc.).
            If `output_flatten` is True, the output will be saved directly in the
            output directory without the subdirectories.
            This is useful when you want the job outputs to be directly revealed
            in the output directory.
            Note that this only works for processes with export=True or end processes
            and make sure the name of the output files won't conflict
            for jobs with each other when flattening.
            It takes 3 possible values
            - None (default): flatten the output for single-job processes only
            - True: flatten the output for all processes
            - False: never flatten the output
        plugin_opts: Options for process-level plugins
        requires: The dependency processes
        scheduler: The scheduler to run the jobs
        scheduler_opts: The options for the scheduler
        script: The script template for the process
        submission_batch: How many jobs to be submited simultaneously.
            The program entrance for some schedulers may take too much resources
            when submitting a job or checking the job status. So we may use a
            smaller number here to limit the simultaneous submissions.

        nexts: Computed from `requires` to build the process relationships
        output_data: The output data (to pass to the next processes)
    """

    name: str | None = None
    desc: str | None = None  # type: ignore
    envs: Mapping[str, Any] | None = None
    envs_depth: int | None = None
    cache: bool | None = None
    dirsig: bool | None = None
    export: bool | None = None
    error_strategy: str | None = None
    num_retries: int | None = None
    template: str | Type[Template] | None = None
    template_opts: Mapping[str, Any] | None = None
    forks: int | None = None
    input: str | Sequence[str] | None = None
    input_data: Any | None = None
    lang: str | None = None
    order: int | None = None
    output: str | Sequence[str] | None = None
    output_flatten: bool | None = None
    plugin_opts: Mapping[str, Any] | None = None
    requires: Type[Proc] | Sequence[Type[Proc]] | None = None
    scheduler: str | None = None  # type: ignore
    scheduler_opts: Mapping[str, Any] | None = None
    script: str | None = None
    submission_batch: int | None = None

    nexts: Sequence[Type[Proc]] | None = None
    output_data: Any | None = None
    workdir: str | Path | None = None
    # metadata that marks the process
    # Can also be used for plugins
    # It's not inheirted
    __meta__: Mapping[str, Any] | None = None

    @classmethod
    def from_proc(
        cls,
        proc: Type[Proc],
        name: str | None = None,
        desc: str | None = None,
        envs: Mapping[str, Any] | None = None,
        envs_depth: int | None = None,
        cache: bool | None = None,
        export: bool | None = None,
        output_flatten: bool | None = None,
        error_strategy: str | None = None,
        num_retries: int | None = None,
        forks: int | None = None,
        input_data: Any | None = None,
        order: int | None = None,
        plugin_opts: Mapping[str, Any] | None = None,
        requires: Sequence[Type[Proc]] | None = None,
        scheduler: str | None = None,
        scheduler_opts: Mapping[str, Any] | None = None,
        submission_batch: int | None = None,
    ) -> Type[Proc]:
        """Create a subclass of Proc using another Proc subclass or Proc itself

        Args:
            proc: The Proc subclass
            name: The new name of the process
            desc: The new description of the process
            envs: The arguments of the process, will overwrite parent one
                The items that are specified will be inherited
            envs_depth: How deep to update the envs when subclassed.
            cache: Whether we should check the cache for the jobs
            export: When True, the results will be exported to
                `<pipeline.outdir>`
                Defaults to None, meaning only end processes will export.
                You can set it to True/False to enable or disable exporting
                for processes
            output_flatten: Whether to flatten the output when saving to the output
                directory. Normally, the output will be saved in a subdirectory named
                after the job index (e.g. `<outdir>/0`, `<outdir>/1`, etc.).
                If `output_flatten` is True, the output will be saved directly in the
                output directory without the subdirectories.
                This is useful when you want the job outputs to be directly revealed
                in the output directory.
                Note that this only works for processes with export=True or
                end processes and make sure the name of the output files won't conflict
                for jobs with each other when flattening.
                It takes 3 possible values
                - None (default): flatten the output for single-job processes only
                - True: flatten the output for all processes
                - False: never flatten the output
            error_strategy: How to deal with the errors
                - retry, ignore, halt
                - halt to halt the whole pipeline, no submitting new jobs
            num_retries: How many times to retry to jobs once error occurs
            forks: New forks for the new process
            input_data: The input data for the process. Only when this process
                is a start process
            order: The order to execute the new process
            plugin_opts: The new plugin options, unspecified items will be
                inherited.
            requires: The required processes for the new process
            scheduler: The new shedular to run the new process
            scheduler_opts: The new scheduler options, unspecified items will
                be inherited.
            submission_batch: How many jobs to be submited simultaneously.
            The program entrance for some schedulers may take too much resources
            when submitting a job or checking the job status. So we may use a
            smaller number here to limit the simultaneous submissions.

        Returns:
            The new process class
        """
        if not name:
            from varname import VarnameException, varname

            try:
                name = varname()  # type: ignore
            except VarnameException as vexc:  # pragma: no cover
                raise ValueError(
                    "Process name cannot be detected from assignment, "
                    "pass one explicitly to `Proc.from_proc(..., name=...)`"
                ) from vexc

        kwargs: Dict[str, Any] = {
            "name": name,
            "export": export,
            "input_data": input_data,
            "requires": requires,
            "nexts": None,
            "output_data": None,
        }

        locs = locals()
        for key in (
            "desc",
            "envs",
            "envs_depth",
            "cache",
            "forks",
            "order",
            "output_flatten",
            "plugin_opts",
            "scheduler",
            "scheduler_opts",
            "error_strategy",
            "num_retries",
            "submission_batch",
        ):
            if locs[key] is not None:
                kwargs[key] = locs[key]

        kwargs["__doc__"] = proc.__doc__
        out = type(name, (proc,), kwargs)
        return out

    def __init_subclass__(cls) -> None:
        """Do the requirements inferring since we need them to build up the
        process relationship
        """
        base = [
            mro
            for mro in cls.__mro__
            if issubclass(mro, Proc) and mro is not Proc and mro is not cls
        ]
        parent = base[0] if base else None
        # cls.requires = cls._compute_requires()
        # triggers cls.__setattr__() to compute requires
        cls.nexts = []
        cls.requires = cls.requires

        if cls.name is None or (
            parent and cls.name == parent.name and "name" not in cls.__dict__
        ):
            cls.name = cls.__dict__.get("__name__") or cls.__name__

        if not is_valid_name(cls.name):
            raise PipenOrProcNameError(
                f"{cls.name} is not a valid process name, expecting " r"'^[\w.-]+$'"
            )

        envs = update_dict(
            parent.envs if parent else None,
            cls.envs,
            depth=0 if not parent or parent.envs_depth is None else parent.envs_depth,
        )
        # So values can be accessed like Proc.envs.a.b
        cls.envs = envs if isinstance(envs, Diot) else Diot(envs or {})
        cls.plugin_opts = update_dict(
            parent.plugin_opts if parent else None,
            cls.plugin_opts,
            try_list=True,
        )
        cls.scheduler_opts = update_dict(
            parent.scheduler_opts if parent else {},
            cls.scheduler_opts,
            try_list=True,
        )
        if callable(cls.input_data):
            cls.input_data = staticmethod(cls.input_data)

        cls.__meta__ = {"procgroup": None}

    def __init__(self, pipeline: Pipen = None) -> None:
        """Constructor

        This is called only at runtime.

        Args:
            pipeline: The Pipen object
        """
        # instance properties
        self.pipeline = pipeline

        self.pbar: ProcPBar | None = None
        self.jobs: List[Any] = []
        self.xqute: Xqute | None = None
        self.__class__.workdir = (
            PanPath(self.pipeline.workdir) / self.name  # type: ignore
        )
        # plugins can modify some default attributes
        plugin.hooks.on_proc_create(self)

        # Compute the properties
        # otherwise, the property can be accessed directly from class vars
        if self.desc is None:
            self.desc: str = desc_from_docstring(self.__class__, Proc)

        if self.export is None:
            self.export = bool(not self.nexts)

        # log the basic information
        self._log_info()

        from .template import get_template_engine

        # template
        self.template = get_template_engine(
            self.template or self.pipeline.config.template
        )
        template_opts = copy_dict(self.pipeline.config.template_opts)
        template_opts.update(self.template_opts or {})
        self.template_opts = template_opts

        plugin_opts = copy_dict(self.pipeline.config.plugin_opts)
        plugin_opts.update(self.plugin_opts or {})
        self.plugin_opts = plugin_opts

        # run them asynchronously later in Pipen.async_run()
        # self.script = self._compute_script()  # type: ignore
        # self.workdir.mkdir(exist_ok=True)

        # Save the file/directory output values to check if they are duplicated
        # when output_flatten is True, since they will be saved in the same directory
        # and there will be conflicts if they have the same name
        self._duplicate_fields_check: dict[str, set] = {}
        # allow scheduler to modify it
        self._export_dir = self.pipeline.outdir / self.name  # type: ignore

    async def _init(self) -> None:
        """Async init for the process"""
        # input
        self.input = self._compute_input()  # type: ignore
        # output
        self.output = self._compute_output()  # type: ignore
        await plugin.hooks.on_proc_input_computed(self)

        if self.output_flatten is None:
            self.output_flatten = self.export and self.size == 1

        from .scheduler import get_scheduler

        # scheduler
        self.scheduler: Type[Scheduler] = get_scheduler(  # type: ignore
            self.scheduler or self.pipeline.config.scheduler
        )

        if self.submission_batch is None:
            self.submission_batch = self.pipeline.config.submission_batch

        self.script = await self._compute_script()  # type: ignore

    async def _prepare_jobs_in_batch(self, indexes: Sequence[int]) -> List[int]:
        """Prepare jobs in batch

        Args:
            indexes: The job indexes to prepare
        """
        cached_jobs = []
        for i in indexes:
            job = await self.xqute.scheduler.create_job(i, "")
            self.jobs.append(job)
            await job.prepare(self)

            if await job.cached:
                cached_jobs.append(job.index)
                await plugin.hooks.on_job_cached(job)
            else:
                envs = {
                    "PIPEN_JOB_INDEX": job.index,
                    "PIPEN_JOB_METADIR_SPEC": str(job.metadir),
                    "PIPEN_JOB_OUTDIR_SPEC": str(job.outdir),
                    "PIPEN_JOB_METADIR": str(job.metadir.mounted),
                    "PIPEN_JOB_OUTDIR": str(job.outdir.mounted),
                }
                await self.xqute.feed(job, envs=envs)

        return cached_jobs

    async def run(self) -> None:
        """Init all other properties and jobs"""
        import asyncio  # noqa: F811
        from xqute import Xqute

        scheduler_opts = copy_dict(self.pipeline.config.scheduler_opts or {}, -1)
        scheduler_opts = update_dict(
            scheduler_opts,
            self.scheduler_opts or {},
            try_list=True,
        )

        self.xqute = Xqute(
            self.scheduler,
            # init_proc will make it self.workdir finally
            workdir=self.workdir.parent,
            submission_batch=self.submission_batch,
            error_strategy=self.error_strategy or self.pipeline.config.error_strategy,
            num_retries=(
                self.pipeline.config.num_retries
                if self.num_retries is None
                else self.num_retries
            ),
            forks=self.forks or self.pipeline.config.forks,
            jobname_prefix=self.name,
            scheduler_opts=scheduler_opts,
        )
        self.submission_batch = self.xqute.scheduler.subm_batch
        await self.xqute.scheduler.init_proc(self)
        prepare_tasks: List[asyncio.Future] = []
        try:
            # for the plugin hooks to access
            self.xqute.proc = self
            # init pbar
            self.pbar = self.pipeline.pbar.proc_bar(
                self.input.data.shape[0], self.name
            )

            await plugin.hooks.on_proc_start(self)
            await self.xqute.run_until_complete(keep_feeding=True)

            # split job preparation into batches (self.submission_batch)
            # for example, job indexes: 0-9 and submission_batch=3
            # will be split into [0,3,6,9], [1,4,7], [2,5,8]
            job_indexes_batches: List[List[int]] = [
                [] for _ in range(self.submission_batch)
            ]
            for i in range(self.input.data.shape[0]):
                job_indexes_batches[i % self.submission_batch].append(i)

            prepare_tasks = [
                asyncio.ensure_future(self._prepare_jobs_in_batch(batch))
                for batch in job_indexes_batches
            ]
            try:
                cached_job_list = await asyncio.gather(*prepare_tasks)
            except BaseException:
                # gather() does not cancel its siblings on the first failure;
                # they would keep calling create_job/prepare/feed into a xqute
                # whose tasks and scheduler transport are about to be torn down.
                for task in prepare_tasks:
                    task.cancel()
                await asyncio.gather(*prepare_tasks, return_exceptions=True)
                raise

            cached_jobs = [i for sublist in cached_job_list for i in sublist]
            if cached_jobs:
                self.log("info", "Cached jobs: %s", brief_list(cached_jobs))

            await self.xqute.stop_feeding()
        except BaseException:
            if self.xqute.is_feeding():
                if self.xqute._tasks is not None:
                    self.xqute._tasks.cancel()
                with suppress(Exception):
                    await self.xqute.stop_feeding()
            else:
                cleanup = getattr(self.xqute.scheduler, "cleanup", None)
                if cleanup is not None:
                    with suppress(Exception):
                        await cleanup()
            raise
        self.pbar.done()
        await plugin.hooks.on_proc_done(
            self,
            (
                False
                if not self.succeeded
                else "cached" if len(cached_jobs) == self.size else True
            ),
        )

    def gc(self):
        """GC process for the process to save memory after it's done"""
        import pandas

        # store the output data for the next processes
        self.__class__.output_data = pandas.DataFrame(
            (job.output for job in sorted(self.jobs, key=lambda j: j.index))
        )

        self._duplicate_fields_check: dict[str, set] = {}

        del self.xqute.jobs[:]
        self.xqute.jobs = []

        del self.xqute
        self.xqute = None

        del self.jobs[:]
        self.jobs = []

        del self.pbar
        self.pbar = None

    def log(
        self,
        level: int | str,
        msg: str,
        *args,
        logger: logging.LoggerAdapter = logger,
    ) -> None:
        """Log message for the process

        Args:
            level: The log level of the record
            msg: The message to log
            *args: The arguments to format the message
            logger: The logging logger
        """
        try:
            msg = msg % args
        except (ValueError, TypeError) as exc:
            raise type(exc)(
                f"Failed to format log message: {msg!r} with args: {args!r}"
            ) from None

        if not isinstance(level, int):
            level = logging.getLevelName(level.upper())
        logger.log(
            level,  # type: ignore
            "[cyan]%s:[/cyan] %s",
            self.name,
            msg,
        )

    # properties
    @cached_property
    def size(self) -> int:
        """The size of the process (# of jobs)"""
        return self.input.data.shape[0]

    @cached_property
    def succeeded(self) -> bool:
        """Check if the process is succeeded (all jobs succeeded)"""
        from xqute import JobStatus

        # _status was updated by xqute
        return all(job._status == JobStatus.FINISHED for job in self.jobs)

    # Private methods
    @classmethod
    def _compute_requires(
        cls,
        requires: Type[Proc] | Sequence[Type[Proc]] = None,
    ) -> Sequence[Type[Proc]]:
        """Compute the required processes and fill the nexts

        Args:
            requires: The required processes. If None, will use `cls.requires`

        Returns:
            None or sequence of Proc subclasses
        """
        if requires is None:
            requires = cls.requires

        if requires is None:
            return requires

        if is_subclass(requires, Proc):
            requires = [requires]  # type: ignore

        # if req is in cls.__bases__, then cls.nexts will be affected by
        # req.nexts
        my_nexts = None if cls.nexts is None else cls.nexts[:]
        for req in requires:  # type: ignore
            if not req.nexts:
                req.nexts = [cls]
            else:
                req.nexts.append(cls)  # type: ignore
        cls.nexts = my_nexts

        return requires  # type: ignore

    def _compute_input(self) -> Mapping[str, Mapping[str, Any]]:
        """Calculate the input based on input and input data

        Returns:
            A dict with type and data
        """
        import pandas
        from .channel import Channel

        # split input keys into keys and types
        input_keys = self.__class__.input
        if input_keys and isinstance(input_keys, str):
            input_keys = strsplit(input_keys, ",")

        if not input_keys:
            raise ProcInputKeyError(f"[{self.name}] No input provided")

        out = Diot(type={}, data=None)
        for input_key_type in input_keys:
            if ":" not in input_key_type:
                out.type[input_key_type] = ProcInputType.VAR
                continue

            input_key, input_type = strsplit(input_key_type, ":", 1)
            if input_type not in ProcInputType.__dict__.values():
                raise ProcInputTypeError(
                    f"[{self.name}] Unsupported input type: {input_type}"
                )
            out.type[input_key] = input_type

        # get the data
        if not self.requires and self.input_data is None:
            out.data = pandas.DataFrame([[None] * len(out.type)])
        elif not self.requires:
            out.data = Channel.create(self.input_data)
        elif callable(self.input_data):
            idata_args = (req.output_data for req in self.requires)  # type: ignore
            out_data = self.__class__.input_data(*idata_args)
            if isinstance(out_data, (str, bytes)):
                out_data = [out_data]

            out.data = Channel.create(out_data)
        else:
            if self.input_data:
                self.log(
                    "warning",
                    "Ignoring input data, this is not a start process.",
                )

            out.data = pandas.concat(
                (req.output_data for req in self.requires),  # type: ignore
                axis=1,
            ).ffill()

        make_df_colnames_unique_inplace(out.data)

        # try match the column names
        # if none matched, use the first columns
        # rest_cols = out.data.columns.difference(out.type, False)
        rest_cols = [col for col in out.data.columns if col not in out.type]
        len_rest_cols = len(rest_cols)
        # matched_cols = out.data.columns.intersection(out.type)
        matched_cols = [col for col in out.data.columns if col in out.type]
        needed_cols = [col for col in out.type if col not in matched_cols]
        len_needed_cols = len(needed_cols)

        if len_rest_cols > len_needed_cols:
            self.log(
                "warning",
                "Wasted %s column(s) of input data.",
                len_rest_cols - len_needed_cols,
            )
        elif len_rest_cols < len_needed_cols:
            self.log(
                "warning",
                "No data column for input: %s, using None.",
                needed_cols[len_rest_cols:],
            )
            # Add None
            # Use loop to keep order
            for needed_col in needed_cols[len_rest_cols:]:
                out.data.insert(out.data.shape[1], needed_col, None)
            len_needed_cols = len_rest_cols

        out.data = out.data.rename(
            columns=dict(zip(rest_cols[:len_needed_cols], needed_cols))
        ).loc[:, list(out.type)]

        return out

    def _compute_output(self) -> Template | List[Template]:
        """Compute the output for jobs to render"""
        from .template import Template

        output = self.__class__.output
        if not output or isinstance(self.output, Template):
            return self.output  # type: ignore[return-value]

        if isinstance(output, (list, tuple)):
            return [
                self.template(oput, **self.template_opts)  # type: ignore[operator]
                for oput in output
            ]

        return self.template(output, **self.template_opts)  # type: ignore[operator]

    async def _compute_script(self) -> Template | None:
        """Compute the script for jobs to render"""
        if not self.__class__.script:
            self.log("warning", "No script specified.")
            return None

        script = self.__class__.script
        if script.startswith("file://"):
            script_file = PanPath(script)
            if not script_file.is_absolute():
                base = get_base(
                    self.__class__,
                    Proc,
                    script,
                    lambda klass: getattr(klass, "script", None),
                )
                script_file = PanPath(inspect.getfile(base)).parent / script_file
            if not await script_file.a_is_file():
                raise ProcScriptFileNotFound(f"No such script file: {script_file}")
            script = await script_file.a_read_text()

        self.script = ignore_firstline_dedent(script)
        if not self.lang:
            self.lang = get_shebang(self.script)

        await plugin.hooks.on_proc_script_computed(self)
        return self.template(self.script, **self.template_opts)  # type: ignore

    def _log_info(self):
        """Log some basic information of the process"""
        from rich import box
        from rich.panel import Panel

        title = (
            f"{self.__meta__['procgroup'].name}/{self.name}"
            if self.__meta__["procgroup"]
            else self.name
        )
        panel = Panel(
            self.desc or "Undescribed",
            title=title,
            box=(
                box.Box(
                    "╭═┬╮\n"
                    "║ ║║\n"
                    "├═┼┤\n"
                    "║ ║║\n"
                    "├═┼┤\n"
                    "├═┼┤\n"
                    "║ ║║\n"
                    "╰═┴╯\n"
                )
                if self.export
                else box.ROUNDED
            ),
            width=get_logpanel_width(),
        )

        logger.info("")
        log_rich_renderable(panel, "cyan", logger.info)
        self.log("info", "workdir: %r", str(self.workdir))
        self.log(
            "info",
            "[yellow]<<<[/yellow] %s",
            [proc.name for proc in self.requires] if self.requires else "[START]",
        )
        self.log(
            "info",
            "[yellow]>>>[/yellow] %s",
            [proc.name for proc in self.nexts] if self.nexts else "[END]",
        )
