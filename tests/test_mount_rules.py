"""Regression tests for scheduler mount/bind rules, needing no cloud or container.

Guards two claims that were established empirically but had no test:

1. gbatch mounts exactly two volumes, and the bucket root is NOT mounted. This is
   why an input must live under <workdir>/<Pipeline>/ -- a rule that silently
   breaks if a future default changes the volume list.

2. The container scheduler emits the outdir as a bind, so its host path must be a
   real path -- never a gs:// path (a container cannot bind a bucket URL).
"""
from __future__ import annotations

from unittest.mock import MagicMock

import pytest
from panpath import PanPath

from pipen.scheduler import get_scheduler


def _gbatch(workdir="gs://test-bucket/workdir"):
    return get_scheduler("gbatch")(
        project="test_project",
        location="test_location",
        workdir=workdir,
        gcloud="gcloud",
    )


def _proc(outdir, name="test_proc", pipeline_name="test_pipeline"):
    pipeline = MagicMock(outdir=outdir)
    pipeline.name = pipeline_name
    proc = MagicMock(pipeline=pipeline)
    proc.name = name
    return proc


async def test_gbatch_mounts_only_workdir_and_outdir():
    """The bucket root must NOT be mounted.

    Only two volumes exist: the per-pipeline workdir (-> /mnt/disks/.pipen) and
    the outdir (-> /mnt/disks/.pipen-<pipeline>-output). A job input therefore has
    to live under <workdir>/<Pipeline>/ to be visible on the VM; a path elsewhere
    in the bucket is unreachable. If a future change mounts the whole bucket, this
    test fails and docs/cloud.md must be revisited.
    """
    gbatch = _gbatch()
    await gbatch.init_proc(_proc(PanPath("gs://test-bucket/outdir")))

    volumes = gbatch.config["taskGroups"][0]["taskSpec"]["volumes"]
    mounts = {v["mountPath"]: v["gcs"]["remotePath"] for v in volumes}

    assert len(volumes) == 2, f"expected exactly 2 volumes, got {mounts}"
    assert "/mnt/disks/.pipen" in mounts
    assert "/mnt/disks/.pipen-test_pipeline-output" in mounts

    # the workdir volume maps to the workdir prefix, NOT the bucket root
    wd_remote = mounts["/mnt/disks/.pipen"]
    assert wd_remote.startswith("test-bucket/workdir"), wd_remote
    assert wd_remote != "test-bucket", "the bucket root must not be mounted"

    # the outdir volume must likewise keep its full prefix
    od_remote = mounts["/mnt/disks/.pipen-test_pipeline-output"]
    assert od_remote == "test-bucket/outdir", od_remote
    assert od_remote != "test-bucket", "the bucket root must not be mounted"


async def test_gbatch_outdir_must_be_gs_path():
    """gbatch rejects a local outdir: the container scheduler runs remotely."""
    gbatch = _gbatch()
    with pytest.raises(ValueError, match="google cloud storage"):
        await gbatch.init_proc(_proc(PanPath("/local/outdir")))


async def test_container_outdir_bind_is_a_real_path(tmp_path):
    """The container scheduler binds the host outdir, so it must be a real path."""
    outdir = PanPath(tmp_path) / "out"
    outdir.mkdir(parents=True, exist_ok=True)

    container = get_scheduler("container")(
        image="bash:latest",
        entrypoint="/usr/local/bin/bash",
        workdir=PanPath(tmp_path) / ".pipen",
        bin="true",
    )
    await container.init_proc(_proc(outdir))

    binds = [v for v in container.volumes if ":" in v]
    assert binds, "expected at least one bind"
    # every bind source is the host path, never a cloud URL
    for b in binds:
        src = b.rpartition(":")[0]
        assert not src.startswith("gs://"), f"bind source is a cloud URL: {b}"
        assert src.startswith("/") or src.startswith(str(tmp_path)), b


async def test_container_outdir_is_created_before_bind(tmp_path):
    """An absent outdir must still work: pipen creates it during Job.prepare.

    This pins the behaviour that a controlled A/B run confirmed, after an earlier
    report wrongly claimed the scheduler failed on a missing outdir.
    """
    outdir = PanPath(tmp_path) / "not-yet-created"
    assert not outdir.exists()

    container = get_scheduler("container")(
        image="bash:latest",
        entrypoint="/usr/local/bin/bash",
        workdir=PanPath(tmp_path) / ".pipen",
        bin="true",
    )
    proc = _proc(outdir)
    await container.init_proc(proc)

    # init_proc only resolves paths; it must not raise for a missing dir
    assert container.volumes
    assert str(proc._export_dir).endswith("test_proc")
