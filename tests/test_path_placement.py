"""Guard the workdir/outdir placement invariant without real cloud storage.

Regression context (scenario 3 validation): whether a job's resolved output is a
gs:// path decides if the user's script can write to it at all. A shell redirect
cannot write to gs:// ("cannot create gs://...: Directory nonexistent"), so a
cloud target needs a cloud-aware writer (cloudsh sink). pipen must therefore
resolve a job's output onto the cloud exactly when the pipeline's outdir is
cloud, and onto the local filesystem when it is not -- for every combination of
local/cloud workdir and outdir.

These tests pin that invariant with no bucket, no credentials and no job
execution. `Proc._export_dir` is the single place pipen decides it
(pipen/proc.py: `self._export_dir = self.pipeline.outdir / self.name`), and
`Job.prepare()` turns it into `job.outdir`, which is what `{{out.xxx}}`
renders against.

Real end-to-end cloud behaviour stays covered by
test_pipen.py::test_cloud_workdir_outdir, which needs credentials.
"""
from __future__ import annotations

import subprocess

import pytest
from panpath import PanPath

from pipen import Pipen, Proc

BUCKET = "gs://pipen-matrix-fixture-bucket"


def _is_cloud(path) -> bool:
    return str(path).startswith("gs://")


class MatrixProc(Proc):
    """A plain export proc: its output goes to outdir."""

    input = "a:var"
    input_data = ["x"]
    output = "b:file:step1.txt"
    script = "echo {{in.a}} > {{out.b}}"


def _proc_for(tmp_path, workdir_cloud, outdir_cloud):
    """Build a real Pipen (so config/template resolve) and one proc from it."""
    workdir = PanPath(f"{BUCKET}/matrix/workdir") if workdir_cloud \
        else PanPath(tmp_path) / "workdir"
    outdir = PanPath(f"{BUCKET}/matrix/outdir") if outdir_cloud \
        else PanPath(tmp_path) / "outdir"
    pipe = Pipen(
        name="MatrixPipe",
        workdir=workdir,
        outdir=outdir,
        cache=False,
        loglevel="warning",
    )
    proc = MatrixProc(pipeline=pipe)
    return pipe, proc


@pytest.mark.forked
@pytest.mark.parametrize(
    "workdir_cloud,outdir_cloud",
    [(False, False), (True, False), (False, True), (True, True)],
    ids=["local-local", "cloud-workdir", "cloud-outdir", "cloud-both"],
)
def test_export_dir_follows_outdir_only(tmp_path, workdir_cloud, outdir_cloud):
    """An export proc's output must be cloud iff OUTDIR is cloud.

    The workdir is irrelevant for export procs: they write into outdir. A cloud
    workdir must not drag the output onto the cloud, and a local workdir must
    not drag a cloud outdir output back to the local disk.
    """
    _, proc = _proc_for(tmp_path, workdir_cloud, outdir_cloud)
    got = proc._export_dir
    assert _is_cloud(got) == outdir_cloud, (
        f"export dir={got} cloud={_is_cloud(got)}, expected {outdir_cloud} "
        f"(workdir_cloud={workdir_cloud}, outdir_cloud={outdir_cloud})"
    )


@pytest.mark.forked
@pytest.mark.parametrize(
    "workdir_cloud,outdir_cloud",
    [(False, False), (True, False), (False, True), (True, True)],
    ids=["local-local", "cloud-workdir", "cloud-outdir", "cloud-both"],
)
def test_export_dir_is_outdir_plus_proc_name(tmp_path, workdir_cloud, outdir_cloud):
    """The export dir must be <outdir>/<proc name>, so output lands where declared."""
    pipe, proc = _proc_for(tmp_path, workdir_cloud, outdir_cloud)
    assert str(proc._export_dir) == f"{pipe.outdir}/MatrixProc"


def test_gs_path_cannot_be_a_shell_redirect_target():
    """Pins WHY the matrix matters, and documents the requirement.

    A cloud output path is not a filesystem path: redirecting into it fails.
    Users must use a cloud-aware writer (cloudsh sink) for cloud outputs.
    """
    r = subprocess.run(
        "echo x > gs://bucket-does-not-exist/nope.txt",
        shell=True, capture_output=True, text=True, timeout=60,
    )
    assert r.returncode != 0, "a shell redirect into gs:// unexpectedly succeeded"
    combined = (r.stdout + r.stderr).lower()
    assert (
        "nonexistent" in combined
        or "no such file" in combined
        or "not found" in combined
    ), combined
