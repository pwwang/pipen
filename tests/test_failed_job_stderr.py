"""Tests for surfacing the stderr of failed jobs."""
import asyncio

from panpath import PanPath
from xqute import JobStatus

from pipen import Proc
from pipen.pipen import _log_failed_job_stderr

from .helpers import pipen  # noqa: F401


class FakeJob:
    """A minimal stand-in for an xqute job."""

    def __init__(self, index, status, stderr_file=None):
        self.index = index
        self._status = status
        if stderr_file is not None:
            self.stderr_file = stderr_file


class FakeProc:
    """A minimal stand-in for a Proc, recording what it logs."""

    name = "TestProc"

    def __init__(self, jobs):
        self.jobs = jobs
        self.records = []

    def log(self, level, msg, *args):
        # Mimic Proc.log, which prefixes the process name.
        self.records.append((level, f"{self.name}: {msg % args}"))


def _stderr_file(tmp_path, content, index=0):
    path = PanPath(tmp_path) / str(index) / "job.stderr"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)
    return path


async def test_log_failed_job_stderr(tmp_path):
    path = _stderr_file(
        tmp_path,
        "Traceback (most recent call last):\n"
        "RuntimeError: Failed to submit job\n",
    )
    proc = FakeProc([FakeJob(0, JobStatus.FAILED, path)])

    await _log_failed_job_stderr(proc)

    assert len(proc.records) == 1
    level, message = proc.records[0]
    assert level == "error"
    assert "TestProc" in message
    assert "#0" in message
    assert str(path) in message
    assert "RuntimeError: Failed to submit job" in message


async def test_log_failed_job_stderr_missing_file(tmp_path):
    path = PanPath(tmp_path) / "0" / "job.stderr"
    proc = FakeProc([FakeJob(0, JobStatus.FAILED, path)])

    await _log_failed_job_stderr(proc)  # must not raise

    assert proc.records == []


async def test_log_failed_job_stderr_unreadable_file(tmp_path):
    # A directory where the stderr file is expected makes the read fail.
    path = PanPath(tmp_path) / "0" / "job.stderr"
    path.mkdir(parents=True)
    proc = FakeProc([FakeJob(0, JobStatus.FAILED, path)])

    await _log_failed_job_stderr(proc)  # must not raise

    assert proc.records == []


async def test_log_failed_job_stderr_empty_file(tmp_path):
    path = _stderr_file(tmp_path, "")
    proc = FakeProc([FakeJob(0, JobStatus.FAILED, path)])

    await _log_failed_job_stderr(proc)

    assert proc.records == []


async def test_log_failed_job_stderr_skips_succeeded(tmp_path):
    path = _stderr_file(tmp_path, "should not be logged")
    proc = FakeProc(
        [
            FakeJob(0, JobStatus.FINISHED, path),
            FakeJob(1, JobStatus.FINISHED, path),
        ]
    )

    await _log_failed_job_stderr(proc)

    assert proc.records == []


async def test_log_failed_job_stderr_no_jobs():
    proc = FakeProc([])

    await _log_failed_job_stderr(proc)

    assert proc.records == []


async def test_log_failed_job_stderr_truncates_tail(tmp_path):
    tail = "RuntimeError: the actual cause"
    path = _stderr_file(tmp_path, "x" * 10000 + tail)
    proc = FakeProc([FakeJob(0, JobStatus.FAILED, path)])

    await _log_failed_job_stderr(proc)

    assert len(proc.records) == 1
    _, message = proc.records[0]
    assert "truncated" in message
    assert tail in message
    # The whole (untruncated) file must not be dumped.
    assert len(message) < 10000


def test_async_run_logs_failed_job_stderr(pipen, tmp_path, caplog):
    """The helper is wired into Pipen.async_run's failure branch."""
    stderr_file = PanPath(tmp_path) / "0" / "job.stderr"
    stderr_file.parent.mkdir(parents=True)
    stderr_file.write_text("RuntimeError: boom-from-stderr\n")

    class FailingProc(Proc):
        input_data = [1]
        script = "true"

        async def _init(self):
            # Skip the real input/output/script computation and scheduler.
            self.jobs = []

        async def run(self):
            self.jobs = [FakeJob(0, JobStatus.FAILED, stderr_file)]

    caplog.set_level("ERROR")
    assert not asyncio.run(pipen.set_starts(FailingProc).async_run())

    assert "Failed job #0 stderr" in caplog.text
    assert "boom-from-stderr" in caplog.text
