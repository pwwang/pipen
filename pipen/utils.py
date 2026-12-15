"""Provide some utilities"""
# pyright: reportFunctionMemberAccess=false
# pyright: reportArgumentType=false
# pyright: reportAssignmentType=false
# pyright: reportAttributeAccessIssue=false
# pyright: reportOptionalMemberAccess=false
# pyright: reportGeneralTypeIssues=false
from __future__ import annotations

import os
import re
import stat
import sys
import importlib
import importlib.util
import logging
import textwrap
import typing
from copy import deepcopy
from datetime import datetime
from itertools import groupby
from operator import itemgetter
from io import StringIO
from os import get_terminal_size, environ
from collections import defaultdict
from pathlib import Path
from typing import (
    TYPE_CHECKING,
    Any,
    Callable,
    DefaultDict,
    Iterable,
    List,
    Mapping,
    Sequence,
    Tuple,
    Type,
)

import diot
import simplug
from panpath import PanPath, CloudPath
from rich.console import Console
from rich.logging import RichHandler as _RichHandler
from rich.text import Text

from .defaults import (
    CONSOLE_DEFAULT_WIDTH,
    CONSOLE_WIDTH_WITH_PANEL,
    CONSOLE_WIDTH_SHIFT,
    LOGGER_NAME,
)
from .version import __version__

if TYPE_CHECKING:  # pragma: no cover
    import pandas
    from rich.segment import Segment
    from rich.console import RenderableType

    from .pipen import Pipen
    from .proc import Proc
    from .procgroup import ProcGroup


__all__ = (
    "logger",
    "get_logger",
    "desc_from_docstring",
    "update_dict",
    "copy_dict",
    "strsplit",
    "get_shebang",
    "ignore_firstline_dedent",
    "get_logpanel_width",
    "log_rich_renderable",
    "brief_list",
    "pipen_banner",
    "get_mtime",
    "is_subclass",
    "load_entrypoints",
    "truncate_text",
    "make_df_colnames_unique_inplace",
    "get_base",
    "mark",
    "get_marked",
    "is_valid_name",
    "load_pipeline",
    "is_loading_pipeline",
    "path_is_symlink_sync",
    "path_is_symlink",
    "path_symlink_to",
    "LOADING_ARGV0",
)

LOADING_ARGV0 = "@pipen"


class RichHandler(_RichHandler):
    """Subclass of rich.logging.RichHandler, showing log levels as a single
    character"""

    def get_level_text(self, record: logging.LogRecord) -> Text:
        """Get the level name from the record.

        Args:
            record: LogRecord instance.

        Returns:
            Text: A tuple of the style and level name.
        """
        level_name = record.levelname
        level_text = Text.styled(
            level_name[0].upper(), f"logging.level.{level_name.lower()}"
        )
        return level_text


class RichConsole(Console):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        try:
            self._width = get_terminal_size().columns
        except (AttributeError, ValueError, OSError):  # maybe not a terminal
            if environ.get("JUPYTER_COLUMNS") is not None:  # pragma: no cover
                self._width = int(environ.get("JUPYTER_COLUMNS"))
            elif environ.get("COLUMNS") is not None:  # pragma: no cover
                self._width = int(environ.get("COLUMNS"))
            else:
                self._width = CONSOLE_DEFAULT_WIDTH

    def _render_buffer(self, buffer: Iterable[Segment]) -> str:
        out = super()._render_buffer(buffer)
        return out.rstrip() + "\n"


logging.lastResort = logging.NullHandler()  # type: ignore
logger_console = RichConsole()
_logger_handler = RichHandler(
    show_path=False,
    show_level=True,
    console=logger_console,
    rich_tracebacks=True,
    omit_repeated_times=False,  # rich 10+
    markup=True,
    log_time_format="%m-%d %H:%M:%S",
    tracebacks_extra_lines=0,
    tracebacks_suppress=[simplug, diot, typing],
)
_logger_handler.setFormatter(
    logging.Formatter("[purple]%(plugin_name)-7s[/purple] %(message)s")
)


def _excepthook(
    type_: Type[BaseException],
    value: BaseException,
    traceback: Any,
) -> None:
    """The excepthook for pipen, to show rich traceback"""
    if issubclass(type_, KeyboardInterrupt):  # pragma: no cover
        logger.error("")
        logger.error("Interrupted by user")
        return

    print("", file=sys.stderr)
    _excepthook.oldhook(type_, value, traceback)


_excepthook.oldhook = sys.excepthook
sys.excepthook = _excepthook


def get_logger(
    name: str = LOGGER_NAME,
    level: str | int = None,
) -> logging.LoggerAdapter:
    """Get the logger by given plugin name

    Args:
        level: The initial level of the logger

    Returns:
        The logger
    """
    log = logging.getLogger(f"pipen.{name}")
    log.addHandler(_logger_handler)

    if level is not None:
        log.setLevel(level.upper() if isinstance(level, str) else level)

    return logging.LoggerAdapter(log, {"plugin_name": name})


logger = get_logger()


def desc_from_docstring(
    obj: Type[Pipen | Proc],
    base: Type[Pipen | Proc],
) -> str | None:
    """Get the description from docstring

    Only extract the summary.

    Args:
        obj: The object with docstring

    Returns:
        The summary as desc
    """
    if not obj.__doc__:
        # If the docstring is empty, use the base's docstring
        # Get the base from mro
        bases = [
            cls
            for cls in obj.__mro__
            if is_subclass(cls, base) and cls != base and cls != obj
        ]
        if not bases:
            return None

        return desc_from_docstring(bases[0], base)

    started: bool = False
    out: List[str] = []
    for line in obj.__doc__.splitlines():
        line = line.strip()
        if not started and not line:
            continue
        if not started:
            out.append(line)
            started = True
        elif line:
            out.append(line)
        else:
            break

    return " ".join(out)


def update_dict(
    parent: Mapping[str, Any],
    new: Mapping[str, Any],
    depth: int = 0,
    try_list: bool = False,
    null_in_list: Any = None,
) -> Mapping[str, Any]:
    """Update the new dict to the parent, but make sure parent does not change

    Args:
        parent: The parent dictionary
        new: The new dictionary
        depth: The depth to be copied. 0 for updating to the deepest level.
        try_list: If True, try to also update the dict in the list
        null_in_list: The value in the list that is considered as null and will not
            update the original value. Only works when try_list is True.

    Examples:
        >>> parent = {"a": {"b": 1}}
        >>> new = {"a": {"c": 2}}
        >>> update_dict(parent, new)
        >>> # {"a": {"b": 1, "c": 2}}
        >>> parent = {"a": [{"b": 1}]}
        >>> new = {"a": [{"c": 2}]}
        >>> update_dict(parent, new, try_list=True)
        >>> # {"a": [{"b": 1, "c": 2}]}

    Returns:
        The updated dictionary or None if both parent and new are None.
    """
    if parent is None and new is None:
        return None

    out = (parent or {}).copy()
    for key, val in (new or {}).items():
        if (
            try_list
            and isinstance(out.get(key), list)
            and isinstance(val, list)
            and depth != 1
        ):
            # If the value is a list, try to update the dict in the list
            for i, item in enumerate(val):
                if (
                    isinstance(item, dict)
                    and i < len(out[key])
                    and isinstance(out[key][i], dict)
                ):
                    out[key][i] = update_dict(
                        out[key][i],
                        item,
                        depth - 1,
                        True,
                        null_in_list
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
            out[key] = update_dict(out[key], val, depth - 1, try_list, null_in_list)

    return out


def copy_dict(dic: Mapping[str, Any], depth: int = 1) -> Mapping[str, Any]:
    """Deep copy a dict

    Args:
        dic: The dict to be copied
        depth: The depth to be deep copied

    Returns:
        The deep-copied dict
    """
    if depth <= 0:
        return deepcopy(dic)

    if depth <= 1:
        return dic.copy()

    return {
        key: copy_dict(val, depth - 1) if isinstance(val, dict) else val
        for key, val in dic.items()
    }


def strsplit(
    string: str,
    sep: str,
    maxsplit: int = -1,
    trim: str = "both",
) -> List[str]:
    """Split the string, with the ability to trim each part."""
    parts = string.split(sep, maxsplit=maxsplit)
    if trim is None:
        return parts
    if trim == "left":
        return [part.lstrip() for part in parts]
    if trim == "right":
        return [part.rstrip() for part in parts]

    return [part.strip() for part in parts]


def get_shebang(script: str) -> str | None:
    """Get the shebang of the script

    Args:
        script: The script string

    Returns:
        None if the script does not contain a shebang, otherwise the shebang
        without `#!` prefix
    """
    script = script.lstrip()
    if not script.startswith("#!"):
        return None

    if "\n" not in script:
        return script[2:].strip()

    shebang_line, _ = strsplit(script, "\n", 1)
    return shebang_line[2:].strip()


def ignore_firstline_dedent(text: str) -> str:
    """Like textwrap.dedent(), but ignore first empty lines

    Args:
        text: The text the be dedented

    Returns:
        The dedented text
    """
    out = []
    started = False
    for line in text.splitlines():
        if not started and not line.strip():
            continue
        if not started:
            started = True
        out.append(line)

    return textwrap.dedent("\n".join(out))


def get_logpanel_width() -> int:
    """Get the width of the log content

    Args:
        max_width: The maximum width to return
            Note that it's not the console width. With console width, you
            have to subtract the width of the log meta info
            (CONSOLE_WIDTH_SHIFT).

    Returns:
        The width of the log content
    """
    return (
        min(
            logger_console.width,
            CONSOLE_WIDTH_WITH_PANEL,
        )
        - CONSOLE_WIDTH_SHIFT
    )


def log_rich_renderable(
    renderable: RenderableType,
    color: str | None,
    logfunc: Callable,
    *args: Any,
    **kwargs: Any,
) -> None:
    """Log a rich renderable to logger

    Args:
        renderable: The rich renderable
        splitline: Whether split the lines or log the entire message
        logfunc: The log function, if message is not the first argument,
            use functools.partial to wrap it
        *args: The arguments to the log function
        **kwargs: The keyword arguments to the log function
    """
    console = Console(
        file=StringIO(),
        width=logger_console.width - CONSOLE_WIDTH_SHIFT,
    )
    console.print(renderable)

    for line in console.file.getvalue().splitlines():
        logfunc(
            f"[{color}]{line}[/{color}]" if color else line,
            *args,
            **kwargs,
        )


def brief_list(blist: List[int]) -> str:
    """Briefly show an integer list, combine the continuous numbers.

    Args:
        blist: The list

    Returns:
        The string to show for the briefed list.
    """
    ret = []
    blist.sort()
    for _, g in groupby(enumerate(blist), lambda x: x[0] - x[1]):
        list_group = list(map(itemgetter(1), g))
        if len(list_group) > 1:
            ret.append(f"{list_group[0]}-{list_group[-1]}")
        else:
            ret.append(str(list_group[0]))
    return ", ".join(ret)


def pipen_banner() -> RenderableType:
    """The banner for pipen

    Returns:
        The banner renderable
    """
    from rich.table import Table

    table = Table(
        width=get_logpanel_width(),
        show_header=False,
        show_edge=False,
        show_footer=False,
        show_lines=False,
        caption=f"version: {__version__}",
    )
    table.add_column(justify="center")
    table.add_row(r"   _____________________________________   __")
    table.add_row(r"   ___  __ \___  _/__  __ \__  ____/__  | / /")
    table.add_row(r"  __  /_/ /__  / __  /_/ /_  __/  __   |/ / ")
    table.add_row(r" _  ____/__/ /  _  ____/_  /___  _  /|  /  ")
    table.add_row(r"/_/     /___/  /_/     /_____/  /_/ |_/   ")
    table.add_row("")

    return table


def _is_local_path(path: Any) -> bool:
    """Return True if path is a local Path (and not a CloudPath)."""
    return isinstance(path, Path) and not isinstance(path, CloudPath)


async def _get_mtime_local(path: Path | str, dir_depth: int) -> float:
    """Fast local implementation of get_mtime using os.lstat/os.stat/os.scandir."""
    try:
        lst = os.lstat(path)
    except OSError:
        return 0.0

    mode = lst.st_mode
    if stat.S_ISLNK(mode):
        try:
            st = os.stat(path)
        except OSError:
            return 0.0

        if stat.S_ISCHR(st.st_mode):
            return 0.0

        if dir_depth == 0 or not stat.S_ISDIR(st.st_mode):
            return lst.st_mtime

        mtime = 0.0
        with os.scandir(path) as entries:
            for entry in entries:
                mtime = max(mtime, await _get_mtime_local(entry.path, dir_depth - 1))
        return mtime

    if stat.S_ISCHR(mode):
        return 0.0

    if dir_depth == 0:
        return lst.st_mtime

    if stat.S_ISREG(mode):
        if 8 <= lst.st_size <= 4096:
            try:
                with open(path, "rb") as f:
                    prefix = f.read(14)
                    if prefix == b"pipen-symlink:" or prefix.startswith(b"symlink:"):
                        dest = (
                            (prefix + f.read())
                            .decode("utf-8")
                            .removeprefix("symlink:")
                            .removeprefix("pipen-symlink:")
                        )
                    else:
                        dest = None
            except (OSError, UnicodeDecodeError):
                dest = None

            if dest is not None:
                dpath = PanPath(dest)
                if isinstance(dpath, CloudPath):
                    if not await dpath.a_is_dir():
                        return lst.st_mtime  # pragma: no cover
                    mtime = 0.0
                    async for file in dpath.a_iterdir():
                        mtime = max(mtime, await get_mtime(file, dir_depth - 1))
                    return mtime

                if not dpath.is_dir():
                    return lst.st_mtime

                mtime = 0.0
                with os.scandir(dpath) as entries:
                    for entry in entries:
                        mtime = max(
                            mtime, await _get_mtime_local(entry.path, dir_depth - 1)
                        )
                return mtime

        return lst.st_mtime

    if not stat.S_ISDIR(mode):  # pragma: no cover
        return lst.st_mtime

    mtime = 0.0
    with os.scandir(path) as entries:
        for entry in entries:
            mtime = max(mtime, await _get_mtime_local(entry.path, dir_depth - 1))
    return mtime


async def get_mtime(
    path: str | Path,  # type: ignore
    dir_depth: int = 1,
) -> float:
    """Get the modification time of a path.
    If path is a directory, try to get the last modification time of the
    contents in the directory at given dir_depth

    Args:
        dir_depth: The depth of the directory to check the
            last modification time
            0 means only check the path itself
            (don't go into directory or follow symlink)

    Returns:
        The last modification time of path
    """
    path = getattr(path, "path", path)
    if not isinstance(path, (Path, CloudPath)):
        path = PanPath(path)  # type: ignore[assignment,abstract]

    if _is_local_path(path):
        return await _get_mtime_local(path, dir_depth)

    mtime = 0.0
    if not await path.a_exists():
        return mtime  # pragma: no cover

    # If it is not any kind of symlink
    if not await path_is_symlink(path):  # type: ignore[arg-type]
        if dir_depth == 0 or not await path.a_is_dir():
            out = (await path.a_stat()).st_mtime
            return out.timestamp() if isinstance(out, datetime) else out

        async for file in path.a_iterdir():  # pragma: no cover
            mtime = max(mtime, await get_mtime(file, dir_depth - 1))

        return mtime  # pragma: no cover

    # Fake symlink
    try:
        dest = (
            (await path.a_read_text())
            .removeprefix("symlink:")
            .removeprefix("pipen-symlink:")
        )
    except (OSError, UnicodeDecodeError):
        # A corrupt or unreadable marker is just a plain file.
        dest = None

    if dest is not None:
        dpath = PanPath(dest)
        if dir_depth == 0 or not await dpath.a_is_dir():
            out = (await path.a_stat(follow_symlinks=False)).st_mtime
            return out.timestamp() if isinstance(out, datetime) else out

        async for file in dpath.a_iterdir():
            mtime = max(mtime, await get_mtime(file, dir_depth - 1))
        return mtime

    out = (await path.a_stat(follow_symlinks=False)).st_mtime
    return out.timestamp() if isinstance(out, datetime) else out


def is_subclass(obj: Any, cls: type) -> bool:
    """Tell if obj is a subclass of cls
    Differences with issubclass is that we don't raise Type error if obj
    is not a class

    Args:
        obj: The object to check
        cls: The class to check

    Returns:
        True if obj is a subclass of cls otherwise False
    """
    try:
        return issubclass(obj, cls)
    except TypeError:
        return False


def load_entrypoints(group: str) -> Iterable[Tuple[str, Any]]:  # pragma: no cover
    """Load objects from setuptools entrypoints by given group name

    Args:
        group: The group name of the entrypoints

    Returns:
        An iterable of tuples with name and the loaded object
    """
    from importlib import metadata as importlib_metadata

    try:
        eps = importlib_metadata.entry_points(group=group)
    except TypeError:
        eps = importlib_metadata.entry_points().get(group, [])  # type: ignore

    yield from ((ep.name, ep.load()) for ep in eps)


def truncate_text(text: str, width: int, end: str = "…") -> str:
    """Truncate a text not based on words/whitespaces
    Otherwise, we could use textwrap.shorten.

    Args:
        text: The text to be truncated
        width: The max width of the the truncated text
        end: The end string of the truncated text
    Returns:
        The truncated text with end appended.
    """
    if len(text) <= width:
        return text

    return text[: (width - len(end))] + end


def make_df_colnames_unique_inplace(thedf: pandas.DataFrame) -> None:
    """Make the columns of a data frame unique

    Args:
        thedf: The data frame
    """
    col_counts: DefaultDict = defaultdict(lambda: 0)
    new_cols = []
    for col in thedf.columns:
        if col_counts[col] == 0:
            new_cols.append(col)
        else:
            new_cols.append(f"{col}_{col_counts[col]}")
        col_counts[col] += 1
    thedf.columns = new_cols


def get_base(
    klass: Type,
    abc_base: Type,
    value: Any,
    value_getter: Callable,
) -> Type:
    """Get the base class where the value was first defined

    Args:
        klass: The class
        abc_base: The very base class to check in __bases__
        value: The value to check
        value_getter: How to get the value from the class

    Returns:
        The base class
    """
    bases = [
        base
        for base in klass.__bases__
        if issubclass(base, abc_base) and value_getter(base) == value
    ]
    if not bases:
        return klass

    return get_base(bases[0], abc_base, value, value_getter)


def mark(**kwargs) -> Callable[[type], type]:
    """Mark a class (e.g. Proc) with given kwargs as metadata

    These marks will not be inherited by the subclasses if the class is
    a subclass of `Proc` or `ProcGroup`.

    Args:
        **kwargs: The kwargs to mark the proc

    Returns:
        The decorator
    """

    def decorator(cls: type) -> type:
        if not getattr(cls, "__meta__", None):
            cls.__meta__ = {}

        cls.__meta__.update(kwargs)
        return cls

    return decorator


def get_marked(cls: type, mark_name: str, default: Any = None) -> Any:
    """Get the marked value from a proc

    Args:
        cls: The proc
        mark_name: The mark name
        default: The default value if the mark is not found

    Returns:
        The marked value
    """
    if not getattr(cls, "__meta__", None):
        return default

    return cls.__meta__.get(mark_name, default)


def is_valid_name(name: str) -> bool:
    """Check if a name is valid for a proc or pipen

    Args:
        name: The name to check

    Returns:
        True if valid, otherwise False
    """
    return re.match(r"^[\w.-]+$", name) is not None


def _get_obj_from_spec(spec: str) -> Any:
    """Get the object from a spec like `<module[.submodule]>:name` or
    `/path/to/script.py:name`

    Args:
        spec: The spec

    Returns:
        The object

    Raises:
        AttributeError: If name cannot be found in the module
    """
    modpath, sep, name = spec.rpartition(":")
    if sep != ":":
        raise ValueError(
            f"Invalid specification: {spec}.\n"
            "It must be in the format '<module[.submodule]>:name' or \n"
            "'/path/to/spec.py:name'"
        )

    path = Path(modpath)
    if path.is_file():
        mspec = importlib.util.spec_from_file_location(path.stem, modpath)
        module = importlib.util.module_from_spec(mspec)
        mspec.loader.exec_module(module)
    else:
        module = importlib.import_module(modpath)

    return getattr(module, name)


async def load_pipeline(
    obj: str | Type[Proc] | Type[ProcGroup] | Type[Pipen] | Pipen,
    argv0: str | None = None,
    argv1p: Sequence[str] | None = None,
    **kwargs: Any,
) -> Pipen:
    """Load a pipeline from a Pipen, Proc or ProcGroup object

    It does not only load the Pipen object or convert the Proc/ProcGroup
    object to Pipen, but also build the process relationships. So that we
    can access `pipeline.procs` and `requires/nexts` of each proc.

    To avoid running the pipeline and notify the plugins that this is just
    for loading the pipeline, `sys.argv[0]` is set to `@pipen`.

    Args:
        obj: The Pipen, Proc or ProcGroup object. It can also be a string in
            the format of `part1:part2` to load the pipeline, where part1 is
            a path to a python file or package directory, and part2 is the name
            of the proc, procgroup or pipeline to load.
            It should be able to be loaded by `getattr(module, part2)`, where
            module is loaded from `part1`.
        argv0: The value to replace sys.argv[0]. "@pipen" will be used
            by default.
        argv1p: The values to replace sys.argv[1:]. Do not replace by default.
        kwargs: The kwargs to pass to the Pipen constructor

    Returns:
        The loaded Pipen object

    Raises:
        TypeError: If obj or loaded obj is not a Pipen, Proc or ProcGroup
        object
    """
    from .pipen import Pipen
    from .proc import Proc
    from .procgroup import ProcGroup

    old_argv = sys.argv
    if argv0 is None:
        # Set it at runtime to allow LOADING_ARGV0 to be monkey-patched
        argv0 = LOADING_ARGV0
    if argv1p is None:
        # Set it at runtime to adopt sys.argv changes
        argv1p = sys.argv[1:]
    sys.argv = [argv0] + list(argv1p)

    try:
        if isinstance(obj, str):
            obj = _get_obj_from_spec(obj)
        if isinstance(obj, Pipen) or (
            isinstance(obj, type) and issubclass(obj, (Pipen, Proc, ProcGroup))
        ):
            pass
        else:
            raise TypeError(
                "Expected a Pipen, Proc, ProcGroup class, or a Pipen object, "
                f"got {type(obj)}"
            )

        pipeline = obj
        if isinstance(obj, type) and issubclass(obj, Proc):
            kwargs.setdefault("name", f"{obj.name}Pipeline")
            pipeline = Pipen(**kwargs).set_starts(obj)

        elif isinstance(obj, type) and issubclass(obj, ProcGroup):
            pipeline = obj().as_pipen(**kwargs)  # type: ignore

        elif isinstance(obj, type) and issubclass(obj, Pipen):
            # Avoid "pipeline" to be used as pipeline name by varname
            (pipeline,) = (obj(**kwargs),)  # type: ignore

        elif isinstance(obj, Pipen):
            pipeline._kwargs.update(kwargs)  # type: ignore

        # Initialize the pipeline so that the arguments definied by
        # other plugins (i.e. pipen-args) to take in place.
        pipeline.workdir = PanPath(pipeline.config.workdir).joinpath(  # type: ignore
            kwargs.get("name", pipeline.name)
        )
        await pipeline._init()  # type: ignore
        # await pipeline.workdir.a_mkdir(parents=True, exist_ok=True)  # type: ignore
        pipeline.build_proc_relationships()  # type: ignore
    finally:
        sys.argv = old_argv

    return pipeline  # type: ignore


def is_loading_pipeline(*flags: str, argv: Sequence[str] | None = None) -> bool:
    """Check if we are loading the pipeline. Works only when
    `argv0` is "@pipen" while loading the pipeline.

    Note if you are using this function at compile time, make
    sure you load your pipeline using the string form (`part1:part2`)
    See more with `load_pipline()`.

    Args:
        *flags: Additional flags to check in sys.argv (e.g. "-h", "--help")
            to determine if we are loading the pipeline
        argv: The arguments to check. sys.argv is used by default.
            Note that the first argument should be included in the check.
            You could typically pass `[sys.argv[0], *your_args]` to this if you want
            to check if `sys.argv[0]` is "@pipen" or `your_args` contains some flags.

    Returns:
        True if we are loading the pipeline (argv[0] == "@pipen"),
        otherwise False
    """
    if argv is None:
        argv = sys.argv

    if len(argv) > 0 and argv[0] == LOADING_ARGV0:
        return True

    if flags:
        return any(flag in argv for flag in flags)

    return False  # pragma: no cover


def path_is_symlink_sync(path: PanPath) -> bool:
    """Check if a path is a symlink synchronously.

    We don't only check the real symlink, but also the fake symlink files
    created by `path_symlink_to()`.

    Args:
        path: The path to check

    Returns:
        True if the path is a symlink, otherwise False
    """
    path = getattr(path, "path", path)
    if isinstance(path, Path):
        if path.is_symlink():
            return True

    if not path.exists():
        return False

    # Check if the path is a fake symlink file
    # Get the size first, to avoid the large files being downloaded
    try:
        path_stat = path.stat()
    except Exception:  # pragma: no cover
        return False

    if path_stat.st_mode is not None and not stat.S_ISREG(path_stat.st_mode):
        return False

    if path_stat.st_size > 4096 or path_stat.st_size < 8:
        return False

    try:
        with path.open("rb") as f:
            prefix = f.read(14)
            return prefix == b"pipen-symlink:" or prefix.startswith(b"symlink:")
    except Exception:  # pragma: no cover
        # If we cannot read the file, it is not a symlink
        return False


async def path_is_symlink(path: PanPath) -> bool:
    """Check if a path is a symlink.

    We don't only check the real symlink, but also the fake symlink files
    created by `path_symlink_to()`.

    Args:
        path: The path to check

    Returns:
        True if the path is a symlink, otherwise False
    """
    path = getattr(path, "path", path)
    if _is_local_path(path):
        try:
            lst = os.lstat(path)
        except OSError:
            return False

        if stat.S_ISLNK(lst.st_mode):
            return True

        if not stat.S_ISREG(lst.st_mode) or lst.st_size > 4096 or lst.st_size < 8:
            return False

        try:
            with open(path, "rb") as f:
                prefix = f.read(14)
                return prefix == b"pipen-symlink:" or prefix.startswith(b"symlink:")
        except OSError:  # pragma: no cover
            return False

    if isinstance(path, Path):
        if await path.a_is_symlink():
            return True  # pragma: no cover

    if not await path.a_exists():  # type: ignore[union-attr]
        return False

    # Check if the path is a fake symlink file
    # Get the size first, to avoid the large files being downloaded
    try:
        path_stat = await path.a_stat()  # type: ignore[union-attr]
    except Exception:  # pragma: no cover
        return False

    if path_stat.st_size > 4096 or path_stat.st_size < 8:
        return False

    try:
        async with path.a_open("rb") as f:  # type: ignore[union-attr]
            prefix = await f.read(14)
            return prefix == b"pipen-symlink:" or prefix.startswith(b"symlink:")
    except Exception:  # pragma: no cover
        # If we cannot read the file, it is not a symlink
        return False


async def path_symlink_to(
    src: PanPath,
    dst: PanPath,
    target_is_directory: bool = False,
) -> None:
    """Create a symbolic link pointing to src named dst.

    Args:
        src: The source path
        dst: The destination path
        target_is_directory: If True, the symbolic link will be to a directory.
    """
    src = getattr(src, "path", src)
    dst = getattr(dst, "path", dst)
    if isinstance(dst, CloudPath) or isinstance(src, CloudPath):
        # Create a fake symlink file for cloud paths
        await src.a_write_text(f"pipen-symlink:{dst}")
    else:
        await src.a_symlink_to(dst, target_is_directory=target_is_directory)
