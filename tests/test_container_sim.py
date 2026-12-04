"""Simulate the container scheduler's runtime contract, with no apptainer.

The requirement under test is a RUNTIME fact: an apptainer image needs an
executable `.singularity.d/runscript`, because `apptainer run <image> <cmd> ...`
passes the trailing arguments to that runscript. Without one apptainer falls back
to `/bin/sh`, which produces `syntax error: unexpected "("`.

pipen cannot exercise that itself, but it CAN be simulated: a shim named
`apptainer` on PATH mimics `apptainer run`'s runscript semantics. The whole
pipen -> wrapper -> runtime contract (argv shape, --pwd, --env, --bind, cwd) is
then exercised with no root, no image pull and no network.

Harness: `DEFAULT_MOUNTED_ROOT` is repointed from `/mnt/disks` (needs root) to a
tmp dir, and every bind target under it is created as a **symlink to its host
directory**. That reproduces what a bind mount does — one file visible under two
names — so the wrapper's writes to mounted paths land in the real metadir.

Tests:
  1. runscript present -> the job's command executes -> PASS
  2. runscript absent  -> the runtime refuses            -> FAIL
  3. the generated argv keeps the documented shape
"""
from __future__ import annotations

import os
import stat
from pathlib import Path

import pytest
from panpath import PanPath

from pipen import Pipen, Proc

SHIM_SRC = r'''#!/usr/bin/env python3
"""Simulated `apptainer run`: honours the image runscript contract."""
import os
import sys

argv = sys.argv[1:]
if not argv or argv[0] != "run":
    sys.stderr.write("shim: expected 'run' first, got %r\n" % (argv[:1],))
    sys.exit(2)

i, pwd, envs = 1, None, {}
while i < len(argv):
    a = argv[i]
    if a == "--pwd":
        pwd = argv[i + 1]; i += 2
    elif a == "--env":
        k, _, v = argv[i + 1].partition("="); envs[k] = v; i += 2
    elif a == "--bind":
        i += 2          # symlinked harness: paths already resolve
    else:
        break

rest = argv[i:]
if not rest:
    sys.stderr.write("shim: no image given\n")
    sys.exit(2)

image, rest = rest[0], rest[1:]
runscript = os.path.join(image, ".singularity.d", "runscript")
if not os.path.isfile(runscript):
    sys.stderr.write("FATAL: no runscript found in %r\n" % image)
    sys.exit(3)

os.environ.update(envs)
if pwd and os.path.isdir(pwd):
    os.chdir(pwd)

os.execvp(rest[0], rest)
'''


@pytest.fixture
def sandbox(tmp_path):
    """Build a directory image, with or without a runscript."""
    def make(with_runscript: bool) -> Path:
        img = Path(tmp_path) / ("img_rs" if with_runscript else "img_nors")
        (img / ".singularity.d").mkdir(parents=True, exist_ok=True)
        if with_runscript:
            rs = img / ".singularity.d" / "runscript"
            rs.write_text('#!/bin/sh\nexec "$@"\n')
            rs.chmod(rs.stat().st_mode | stat.S_IEXEC)
        return img
    return make


@pytest.fixture
def shim(tmp_path, monkeypatch):
    """A fake `apptainer` on PATH, plus a writable stand-in for /mnt/disks."""
    from pipen.scheduler import ContainerScheduler

    bindir = Path(tmp_path) / "shimbin"
    bindir.mkdir()
    exe = bindir / "apptainer"
    exe.write_text(SHIM_SRC)
    exe.chmod(0o755)
    monkeypatch.setenv("PATH", f"{bindir}{os.pathsep}{os.environ['PATH']}")

    fake = Path(tmp_path) / "mntdisks"
    fake.mkdir()
    monkeypatch.setattr(
        ContainerScheduler, "DEFAULT_MOUNTED_ROOT", str(fake), raising=True
    )
    return str(exe)


def _pipeline(tmp_path, image: Path, entrypoint="/bin/bash"):
    class P1(Proc):
        input = "a"
        input_data = [1]
        output = "outfile:file:{{in.a}}.txt"
        script = "echo {{in.a}} > {{out.outfile}}"

    outdir = Path(tmp_path) / "out"
    outdir.mkdir(parents=True, exist_ok=True)

    return Pipen(
        name="ContSim",
        scheduler="container",
        workdir=PanPath(Path(tmp_path) / ".pipen"),
        outdir=PanPath(outdir),
        scheduler_opts={
            "bin": "apptainer",        # resolved via PATH -> the shim
            "image": str(image),
            "entrypoint": entrypoint,  # bash: the wrapper uses `set -o pipefail`
        },
        cache=False,
        loglevel="info",
    ).set_starts(P1)


async def _run(pipe):
    """Run, emulating bind mounts as symlinks so mounted paths share files."""
    from pipen.scheduler import ContainerScheduler

    root = str(ContainerScheduler.DEFAULT_MOUNTED_ROOT)
    original = ContainerScheduler.init_proc

    async def init_then_link(self, proc):
        await original(self, proc)
        for vol in self.volumes:
            host, _, target = vol.rpartition(":")
            if not target.startswith(root):
                continue
            Path(target).parent.mkdir(parents=True, exist_ok=True)
            if not Path(target).exists():
                os.symlink(host, target)

    ContainerScheduler.init_proc = init_then_link
    try:
        return await pipe.async_run()
    finally:
        ContainerScheduler.init_proc = original


async def test_simulated_apptainer_with_runscript_runs_the_job(
    tmp_path, sandbox, shim
):
    """With a runscript the contract holds and the job's output is produced."""
    image = sandbox(with_runscript=True)
    pipe = _pipeline(tmp_path, image)
    ok = await _run(pipe)

    produced = sorted((Path(tmp_path) / "out").rglob("*.txt"))
    assert ok, "pipeline reported failure"
    assert produced, "no output file was produced"
    assert produced[0].read_text().strip() == "1"


async def test_simulated_apptainer_without_runscript_fails(
    tmp_path, sandbox, shim
):
    """Without a runscript the runtime refuses, exactly as apptainer does.

    The regression guard: the requirement is real, and a pipeline must not report
    success from an image the runtime rejected.

    pipen's default error_strategy is `ignore`, so a failed job does NOT raise --
    it makes the run return False. Assert on that, plus the recorded rc, so this
    holds whatever the strategy.
    """
    image = sandbox(with_runscript=False)
    pipe = _pipeline(tmp_path, image)

    ok = await _run(pipe)
    assert ok is False, "pipeline reported success from a rejected image"

    # the runtime's refusal must be visible in the job's stderr
    stderrs = list((Path(tmp_path) / ".pipen").rglob("job.stderr"))
    assert stderrs, "no job.stderr was written"
    combined = " ".join(p.read_text() for p in stderrs).lower()
    assert "runscript" in combined, combined[:800]


async def test_wrapper_argv_keeps_the_runtime_contract(tmp_path, sandbox, shim):
    """The generated command keeps the shape the runtime depends on.

    Order matters: `run`, options, THE IMAGE, the entrypoint, the wrapped script.
    A dropped entrypoint or a reordered image would break every container job.
    """
    image = sandbox(with_runscript=True)
    pipe = _pipeline(tmp_path, image)
    await _run(pipe)

    submissions = list((Path(tmp_path) / ".pipen").rglob("*.submission"))
    assert submissions, "no submission file was written"
    cmd = submissions[0].read_text().replace("\\\n", " ")

    assert " run " in cmd
    assert str(image) in cmd, "image missing from the command"
    assert "--pwd" in cmd
    assert "--bind" in cmd
    assert cmd.index(str(image)) < cmd.index("/bin/bash"), cmd
