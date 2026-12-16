"""A pipeline framework for python"""

from __future__ import annotations

from typing import TYPE_CHECKING

# Use from pipen.channel import Channel instead of
# from pipen import Channel
# This slows down import
# from .channel import Channel
from .version import __version__

if TYPE_CHECKING:  # pragma: no cover
    from .pipen import Pipen, run, async_run
    from .proc import Proc
    from .procgroup import ProcGroup
    from .pluginmgr import plugin

__all__ = (
    "Pipen",
    "Proc",
    "ProcGroup",
    "run",
    "async_run",
    "plugin",
    "__version__",
)

_LAZY_IMPORTS = {
    "Pipen": (".pipen", "Pipen"),
    "run": (".pipen", "run"),
    "async_run": (".pipen", "async_run"),
    "Proc": (".proc", "Proc"),
    "ProcGroup": (".procgroup", "ProcGroup"),
    "plugin": (".pluginmgr", "plugin"),
}


def __getattr__(name: str):
    if name in _LAZY_IMPORTS:
        from importlib import import_module

        mod_name, attr_name = _LAZY_IMPORTS[name]
        val = getattr(import_module(mod_name, __name__), attr_name)
        globals()[name] = val
        return val
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def __dir__():  # pragma: no cover
    return sorted(set(globals()) | set(__all__))
