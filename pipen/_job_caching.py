"""Provide JobCaching class that implements caching for jobs"""
# pyright: reportAttributeAccessIssue=false
# pyright: reportArgumentType=false
from __future__ import annotations

import os
from typing import TYPE_CHECKING, Any
from contextlib import suppress
from datetime import datetime
from difflib import unified_diff

from diot import Diot
from simpleconf import Config
from xqute import Job as XquteJob

from .defaults import ProcInputType, ProcOutputType
from .utils import _is_local_path, get_mtime, path_is_symlink

try:
    import rtoml as _rtoml
except ImportError:  # pragma: no cover
    _rtoml = None  # type: ignore[assignment]

if TYPE_CHECKING:
    from xqute.path import SpecPath


def _loads_toml(content: str) -> dict[str, Any]:
    if _rtoml is not None:
        return _rtoml.loads(content, none_value="null")
    return Config.load(content, loader="tomls")  # pragma: no cover


class JobCaching:
    """Provide caching functionality of jobs"""

    @property
    def signature_file(self) -> SpecPath:
        """Get the path to the signature file

        Returns:
            The path to the signature file
        """
        return self.metadir / "job.signature.toml"

    async def cache(self) -> None:
        """write signature to signature file"""
        dirsig = (
            self.proc.pipeline.config.dirsig
            if self.proc.dirsig is None
            else self.proc.dirsig
        )
        # Check if mtimes of input is greater than those of output
        try:
            max_mtime = await get_mtime(self.script_file, 0)
        except Exception:  # pragma: no cover
            max_mtime = 0

        # Make self.input serializable
        input_data = {}
        for inkey, intype in self.proc.input.type.items():
            if intype == ProcInputType.VAR:
                input_data[inkey] = self.input[inkey]
                continue

            if intype in (ProcInputType.FILE, ProcInputType.DIR):
                if self.input[inkey] is None:
                    input_data[inkey] = None
                else:
                    input_data[inkey] = str(self.input[inkey].spec)
                    max_mtime = max(
                        max_mtime,
                        await get_mtime(self.input[inkey].spec, dirsig),
                    )

            if intype in (ProcInputType.FILES, ProcInputType.DIRS):
                if self.input[inkey] is None:  # pragma: no cover
                    input_data[inkey] = None
                else:
                    input_data[inkey] = []
                    for file in self.input[inkey]:
                        input_data[inkey].append(str(file.spec))
                        max_mtime = max(max_mtime, await get_mtime(file.spec, dirsig))

        # Make self.output serializable
        output_data = {}
        for outkey, outval in self._output_types.items():
            if outval in (ProcOutputType.FILE, ProcInputType.DIR):
                output_data[outkey] = str(self.output[outkey].spec)
                max_mtime = max(
                    max_mtime,
                    await get_mtime(self.output[outkey].spec, dirsig),
                )
            else:
                output_data[outkey] = self.output[outkey]

        signature = {
            "input": {
                "type": self.proc.input.type,
                "data": input_data,
            },
            "output": {"type": self._output_types, "data": output_data},
            "ctime": float("inf") if max_mtime == 0 else max_mtime,
        }
        sig_file = self.signature_file
        sig_p = getattr(sig_file, "path", sig_file)
        toml_str = Diot(signature).to_toml()
        if _is_local_path(sig_p):
            with open(sig_p, "w", encoding="utf-8") as f:
                f.write(toml_str)
        else:
            async with sig_file.a_open("w") as f:
                await f.write(toml_str)

    async def _clear_output(self) -> None:
        """Clear output if not cached"""
        self.log("debug", "Clearing previous output files.")
        for outkey, outval in self._output_types.items():
            if outval not in (ProcOutputType.FILE, ProcOutputType.DIR):
                continue

            path = self.output[outkey].spec
            if not await path.a_exists() and await path_is_symlink(path):  # dead link
                await path.a_unlink()
            elif await path.a_exists():
                if not await path.a_is_dir():
                    await path.a_unlink()
                else:
                    with suppress(Exception):
                        await path.a_rmtree()
                    # in case rmtree fails anyhow
                    await path.a_mkdir(exist_ok=True)

    async def _check_cached(self) -> bool:
        """Check if the job is cached based on signature

        Returns:
            True if the job is cached otherwise False
        """
        sig_file = self.signature_file
        sig_p = getattr(sig_file, "path", sig_file)
        if _is_local_path(sig_p):
            with open(sig_p, "r", encoding="utf-8") as sf:
                sig_text = sf.read()
        else:  # pragma: no cover
            async with sig_file.a_open("r") as sf:
                sig_text = await sf.read()

        signature = _loads_toml(sig_text)

        dirsig = (
            self.proc.pipeline.config.dirsig
            if self.proc.dirsig is None
            else self.proc.dirsig
        )

        try:
            sig_in = signature["input"]
            sig_out = signature["output"]
            # check if inputs/outputs are still the same
            if (
                sig_in["type"] != self.proc.input.type
                or sig_out["type"] != self._output_types
            ):
                self.log("debug", "Not cached (input or output types are different)")

                for diff in unified_diff(
                    Diot(
                        input=sig_in["type"],
                        output=sig_out["type"],
                    ).to_toml().splitlines(),  # type: ignore
                    Diot(
                        input=self.proc.input.type,
                        output=self._output_types,
                    ).to_toml().splitlines(),  # type: ignore
                    lineterm="",
                ):
                    if (
                        (diff.startswith("+") or diff.startswith("-"))
                        and not diff.startswith("+++") and not diff.startswith("---")
                    ):
                        self.log("debug", "// %s", diff)

                return False

            sig_ctime = signature["ctime"]
            # check if any script file is newer
            script_mtime = await get_mtime(self.script_file, 0)
            if script_mtime > sig_ctime + 1e-3:
                self.log(
                    "debug",
                    "Not cached (script file is newer: %s > %s)",
                    datetime.fromtimestamp(script_mtime).isoformat(),
                    datetime.fromtimestamp(sig_ctime).isoformat(),
                )
                return False

            # Check if input is different
            for inkey, intype in self.proc.input.type.items():
                sig_indata = sig_in["data"].get(inkey)

                if intype == ProcInputType.VAR:
                    if sig_indata != self.input[inkey]:
                        self.log(
                            "debug",
                            "Not cached (input %s:%s is different)",
                            inkey,
                            intype,
                        )
                        self.log("debug", "// -%s", sig_indata)
                        self.log("debug", "// +%s", self.input[inkey])
                        return False

                elif int(self.input[inkey] is None) + int(sig_indata is None) == 1:
                    # one is None, the other is not
                    self.log(
                        "debug",
                        "Not cached (input %s:%s is different; "
                        "it is <%s> in signature, but <%s> in data)",
                        inkey,
                        intype,
                        type(sig_indata).__name__,
                        type(self.input[inkey]).__name__,
                    )
                    return False

                elif self.input[inkey] is None and sig_indata is None:
                    continue

                elif intype in (ProcInputType.FILE, ProcInputType.DIR):
                    if sig_indata != str(self.input[inkey].spec):
                        self.log(
                            "debug",
                            "Not cached (input %s:%s is different)",
                            inkey,
                            intype,
                        )
                        self.log("debug", "// -%s", sig_indata)
                        self.log("debug", "// +%s", self.input[inkey].spec)
                        return False

                    mtime = await get_mtime(self.input[inkey].spec, dirsig)
                    if mtime > sig_ctime + 1e-3:
                        self.log(
                            "debug",
                            "Not cached (Input file %r is newer: %s > %s)",
                            inkey,
                            datetime.fromtimestamp(mtime).isoformat(),
                            datetime.fromtimestamp(sig_ctime).isoformat(),
                        )
                        return False

                # FILES/DIRS

                # self.input[inkey] can't be None with intype files/dirs
                # elif sig_indata is None:  # both None
                #     continue

                elif not isinstance(sig_indata, list):  # pragma: no cover
                    self.log(
                        "debug",
                        "Not cached (input %s:%s is different, "
                        "%s detected in signature)",
                        inkey,
                        intype,
                        type(sig_indata).__name__,
                    )
                    return False

                else:  # both list
                    if len(sig_indata) != len(self.input[inkey]):  # pragma: no cover
                        self.log(
                            "debug",
                            "Not cached (input %s:%s length is different: %s != %s)",
                            inkey,
                            intype,
                            len(sig_indata),
                            len(self.input[inkey]),
                        )
                        return False

                    for i, file in enumerate(self.input[inkey]):
                        if sig_indata[i] != str(file.spec):  # pragma: no cover
                            self.log(
                                "debug",
                                "Not cached "
                                "(input %s:%s at index %s is different: %s != %s)",
                                inkey,
                                intype,
                                i,
                                sig_indata[i],
                                str(self.input[inkey][i].spec),
                            )
                            return False

                        mtime = await get_mtime(file.spec, dirsig)
                        if mtime > sig_ctime + 1e-3:
                            self.log(
                                "debug",
                                "Not cached "
                                "(input %s:%s at index %s is newer: %s > %s)",
                                inkey,
                                intype,
                                i,
                                datetime.fromtimestamp(mtime).isoformat(),
                                datetime.fromtimestamp(sig_ctime).isoformat(),
                            )
                            return False

            # Check if output is different
            for outkey, outtype in self._output_types.items():
                sig_outdata = sig_out["data"].get(outkey)
                if outtype == ProcOutputType.VAR:
                    if sig_outdata != self.output[outkey]:  # pragma: no cover
                        self.log(
                            "debug",
                            "Not cached (output %s:%s is different)",
                            outkey,
                            outtype,
                        )
                        self.log("debug", "// -%s", sig_outdata)
                        self.log("debug", "// +%s", self.output[outkey])
                        return False

                else:  # FILE/DIR
                    out_spec = self.output[outkey].spec
                    if sig_outdata != str(out_spec):  # pragma: no cover
                        self.log(
                            "debug",
                            "Not cached (output %s:%s is different)",
                            outkey,
                            outtype,
                        )
                        self.log("debug", "// -%s", sig_outdata)
                        self.log("debug", "// +%s", out_spec)
                        return False

                    out_exists = (
                        os.path.exists(out_spec)
                        if _is_local_path(out_spec)
                        else await out_spec.a_exists()
                    )
                    if not out_exists:
                        self.log(
                            "debug",
                            "Not cached (output %s:%s was removed)",
                            outkey,
                            outtype,
                        )
                        return False

        except Exception as exc:  # pragma: no cover
            # meaning signature is incomplete
            # or any file is deleted
            self.log("debug", "Not cached (%s)", exc)
            return False

        return True

    @property
    async def cached(self) -> bool:
        """Check if a job is cached

        Returns:
            True if the job is cached otherwise False
        """
        out = True
        proc_cache = (
            self.proc.pipeline.config.cache
            if self.proc.cache is None
            else self.proc.cache
        )
        if not proc_cache:
            self.log(
                "debug",
                "Not cached (proc.cache is False)",
            )
            out = False
        else:
            rc_file = self.rc_file
            rc_p = getattr(rc_file, "path", rc_file)
            if type(self).get_rc is XquteJob.get_rc and _is_local_path(rc_p):
                try:
                    with open(rc_p, "r", encoding="utf-8") as f:
                        rc = int(f.read())
                except (FileNotFoundError, ValueError, TypeError, OSError):
                    rc = -9
            else:
                rc = await self.get_rc()

            if rc != 0:
                self.log(
                    "debug",
                    "Not cached (job.rc != 0)",
                )
                out = False
            elif proc_cache == "force":
                try:
                    await self.cache()
                except Exception:  # pragma: no cover
                    # FileNotFoundError, google.api_core.exceptions.NotFound, etc
                    out = False
                else:
                    out = True
            else:
                sig_file = self.signature_file
                sig_p = getattr(sig_file, "path", sig_file)
                sig_exists = (
                    os.path.isfile(sig_p)
                    if _is_local_path(sig_p)
                    else await sig_file.a_is_file()
                )
                if not sig_exists:
                    self.log(
                        "debug",
                        "Signature file not found, this is probably an obselete job.",
                    )
                    await self.cache()

                out = await self._check_cached()

        if not out:
            await self._clear_output()

        return out
