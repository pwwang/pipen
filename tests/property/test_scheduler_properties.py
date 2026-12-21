"""Property tests for scheduler invariants that need no cloud infrastructure."""
from __future__ import annotations

import asyncio
import re
from types import SimpleNamespace

import pytest
from hypothesis import given, settings, strategies as st
from panpath import PanPath

from pipen.scheduler import get_scheduler


_valid_name = st.text(
    alphabet="abcXYZ09_-", min_size=1, max_size=8
).filter(lambda s: re.match(r"^[\w.-]+$", s) is not None)


@settings(max_examples=50, deadline=None, database=None)
@given(
    pipe_name=_valid_name,
    proc_name=_valid_name,
    bucket=st.text(alphabet="abcxy09_-", min_size=1, max_size=6),
    prefix=st.text(alphabet="abcxy09_-", min_size=1, max_size=6),
)
def test_gbatch_init_proc_export_dir_and_labels(pipe_name, proc_name, bucket, prefix):
    """GbatchScheduler maps the export dir with proc name and lowercases labels."""
    outdir = PanPath(f"gs://{bucket}/{prefix}")
    gbatch = get_scheduler("gbatch")(
        project="test_project",
        location="test_location",
        workdir=PanPath(f"gs://{bucket}/workdir"),
        gcloud="gcloud",
    )
    proc = SimpleNamespace(
        pipeline=SimpleNamespace(name=pipe_name, outdir=outdir),
        name=proc_name,
    )
    asyncio.run(gbatch.init_proc(proc))
    volumes = gbatch.config["taskGroups"][0]["taskSpec"]["volumes"]
    assert len(volumes) == 2
    work_vols = [v for v in volumes if v["mountPath"] == "/mnt/disks/.pipen"]
    assert len(work_vols) == 1
    assert work_vols[0]["gcs"]["remotePath"].startswith(f"{bucket}/workdir")
    out_vols = [
        v for v in volumes if v["mountPath"].endswith(f"-{pipe_name}-output")
    ]
    assert len(out_vols) == 1
    mounted_outdir = out_vols[0]["mountPath"]
    assert str(proc._export_dir) == f"{outdir}/{proc_name}"
    assert str(proc._export_dir.mounted) == f"{mounted_outdir}/{proc_name}"

    labels = gbatch.config["labels"]
    assert labels["pipeline"] == pipe_name.lower()
    assert labels["proc"] == proc_name.lower()

    # gbatch rejects a local outdir
    bad_proc = SimpleNamespace(
        pipeline=SimpleNamespace(name="P", outdir=PanPath("/local/out")),
        name="Proc",
    )
    with pytest.raises(ValueError, match="google cloud storage"):
        asyncio.run(gbatch.init_proc(bad_proc))


@settings(max_examples=50, deadline=None, database=None)
@given(
    pair=st.sampled_from(
        [
            ("local", True),
            ("sge", True),
            ("slurm", True),
            ("ssh", True),
            ("gbatch", False),
            ("container", False),
        ]
    )
)
def test_scheduler_fs_shared_contract(pair):
    """Local/queue schedulers share the filesystem; gbatch/container do not."""
    sched_name, fs_shared = pair
    cls = get_scheduler(sched_name)
    assert cls.fs_shared is fs_shared


def test_gbatch_init_proc_cleanup_does_not_mask_error(tmp_path, monkeypatch):
    """A failing teardown during init_proc must not mask the original error."""
    gbatch = get_scheduler("gbatch")(
        project="test_project",
        location="test_location",
        workdir=PanPath("gs://test-bucket/workdir"),
        gcloud="gcloud",
    )
    called = []

    async def boom():
        called.append(True)
        raise RuntimeError("teardown failed")

    monkeypatch.setattr(gbatch, "cleanup", boom, raising=False)
    proc = SimpleNamespace(
        pipeline=SimpleNamespace(name="P", outdir=PanPath(tmp_path) / "localout"),
        name="Proc",
    )
    with pytest.raises(ValueError, match="google cloud storage"):
        asyncio.run(gbatch.init_proc(proc))
    assert called == [True]
