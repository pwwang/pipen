"""Simulate the sge and ssh schedulers, with no cluster and no SSH server.

Both schedulers shell out to commands, so both are simulatable by putting fakes
on PATH — the same technique used for apptainer.

sge: qsub / qstat / qdel, with the exact output shape xqute parses:
     `Your job 613815 (...) has been submitted`  -> stdout.split()[2]

ssh: an `ssh` binary. xqute's SSHClient builds
       ssh -o ControlMaster=auto -o ControlPath=<sock> -o ControlPersist=N <srv> true
     for connect, and
       ssh -o ControlPath=<sock> <srv> <python> submitter.py <name> <cwd> <cmd...>
     for submit. The shim runs the command locally, which is what a real single
     remote host would do for the observable behaviour we care about.

What this pins: pipen drives both schedulers end to end (job submission, jid
capture, status polling, output collection) without touching a real scheduler.
It does NOT prove anything about SGE's or sshd's real behaviour.
"""
from __future__ import annotations

import os
import stat
from pathlib import Path

import pytest
from panpath import PanPath

from pipen import Pipen, Proc

# ---------------------------------------------------------------- sge shims
QSUB_SRC = r'''#!/usr/bin/env python3
"""Fake qsub: run the job in the background, print SGE's submit line."""
import os
import subprocess
import sys

script = sys.argv[-1]
with open(script) as f:
    text = f.read()
# the wrapped script carries `#$ -N <name>` as comments; find its name
name = "job"
for line in text.splitlines():
    if line.startswith("#$ -N "):
        name = line.split(None, 2)[2]
        break

# strip the #$-prefixed directives so it runs as plain shell
body = "\n".join(l for l in text.splitlines() if not l.startswith("#$ "))

import tempfile
fd, path = tempfile.mkstemp(suffix=".sh")
os.write(fd, body.encode())
os.close(fd)
os.chmod(path, 0o755)

logdir = os.environ["QSUB_LOGDIR"]
jid = str(os.getpid())
with open(os.path.join(logdir, jid + ".name"), "w") as f:
    f.write(name)

proc = subprocess.Popen(["/bin/bash", path], start_new_session=True)
with open(os.path.join(logdir, jid + ".pid"), "w") as f:
    f.write(str(proc.pid))

print("Your job %s (%s) has been submitted" % (jid, name))
sys.exit(0)
'''

QSTAT_SRC = r'''#!/usr/bin/env python3
"""Fake qstat -j <jid>: exit 0 while the job runs, 1 once it is gone."""
import os
import sys

jid = sys.argv[-1]
logdir = os.environ["QSUB_LOGDIR"]
pidfile = os.path.join(logdir, jid + ".pid")
if not os.path.exists(pidfile):
    sys.exit(1)
try:
    pid = int(open(pidfile).read().strip())
except (OSError, ValueError):
    sys.exit(1)
try:
    os.kill(pid, 0)
except ProcessLookupError:
    sys.exit(1)
except PermissionError:
    pass
sys.exit(0)
'''

QDEL_SRC = r'''#!/usr/bin/env python3
"""Fake qdel <jid>: kill the recorded pid."""
import os
import signal
import sys

jid = sys.argv[-1]
logdir = os.environ["QSUB_LOGDIR"]
pidfile = os.path.join(logdir, jid + ".pid")
if os.path.exists(pidfile):
    try:
        os.kill(int(open(pidfile).read().strip()), signal.SIGKILL)
    except (OSError, ValueError):
        pass
sys.exit(0)
'''

# ---------------------------------------------------------------- ssh shim
SSH_SRC = r'''#!/usr/bin/env python3
"""Fake ssh: run the remote command locally.

Handles the two shapes xqute's SSHClient emits:
  connect: ssh -o ... ControlPath=<sock> ... <server> true
  submit:  ssh -o ControlPath=<sock> <server> <cmd...>

A real ssh with ControlMaster creates <sock>; the client checks for it, so the
shim creates it too.
"""
import os
import subprocess
import sys

argv = sys.argv[1:]
sock = None
i = 0
while i < len(argv):
    a = argv[i]
    if a == "-o" and i + 1 < len(argv):
        opt = argv[i + 1]
        if opt.startswith("ControlPath="):
            sock = opt.split("=", 1)[1]
        i += 2
    elif a in ("-p", "-i") and i + 1 < len(argv):
        i += 2
    elif a == "-o":
        i += 2
    else:
        break

rest = argv[i:]
if not rest:
    sys.exit(0)

server, rest = rest[0], rest[1:]

if sock:
    try:
        open(sock, "a").close()
    except OSError:
        pass

if not rest:
    sys.exit(0)

proc = subprocess.run(rest)
sys.exit(proc.returncode)
'''


def _write_exe(path: Path, src: str) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(src)
    path.chmod(path.stat().st_mode | stat.S_IEXEC)
    return str(path)


@pytest.fixture
def sge_bins(tmp_path, monkeypatch):
    """qsub/qstat/qdel shims on PATH, plus the log dir they share."""
    bindir = tmp_path / "sgebin"
    logdir = tmp_path / "sgelog"
    logdir.mkdir()
    for name, src in (("qsub", QSUB_SRC), ("qstat", QSTAT_SRC), ("qdel", QDEL_SRC)):
        _write_exe(bindir / name, src)
    monkeypatch.setenv("PATH", f"{bindir}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setenv("QSUB_LOGDIR", str(logdir))
    return bindir


@pytest.fixture
def ssh_bin(tmp_path, monkeypatch):
    """An `ssh` shim on PATH."""
    bindir = tmp_path / "sshbin"
    _write_exe(bindir / "ssh", SSH_SRC)
    monkeypatch.setenv("PATH", f"{bindir}{os.pathsep}{os.environ['PATH']}")
    return bindir


def _pipeline(tmp_path, scheduler, opts, name):
    class P1(Proc):
        input = "a"
        input_data = [1]
        output = "outfile:file:{{in.a}}.txt"
        script = "echo {{in.a}} > {{out.outfile}}"

    workdir = tmp_path / ".pipen"
    outdir = tmp_path / "out"
    outdir.mkdir(parents=True, exist_ok=True)

    return Pipen(
        name=name,
        scheduler=scheduler,
        scheduler_opts=opts,
        workdir=PanPath(workdir),
        outdir=PanPath(outdir),
        cache=False,
        loglevel="info",
    ).set_starts(P1)


# ------------------------------------------------------------------- tests
async def test_sge_scheduler_runs_a_job_through_qsub(tmp_path, sge_bins):
    """pipen submits via qsub, polls qstat, and collects the output."""
    pipe = _pipeline(
        tmp_path,
        "sge",
        {
            "qsub": str(sge_bins / "qsub"),
            "qstat": str(sge_bins / "qstat"),
            "qdel": str(sge_bins / "qdel"),
        },
        "SgeSim",
    )
    ok = await pipe.async_run()

    produced = sorted((tmp_path / "out").rglob("*.txt"))
    assert ok, "sge pipeline reported failure"
    assert produced, "no output produced"
    assert produced[0].read_text().strip() == "1"


async def test_sge_qsub_is_actually_called(tmp_path, sge_bins):
    """The submission really went through qsub, not a fallback path."""
    pipe = _pipeline(
        tmp_path,
        "sge",
        {
            "qsub": str(sge_bins / "qsub"),
            "qstat": str(sge_bins / "qstat"),
            "qdel": str(sge_bins / "qdel"),
        },
        "SgeCalled",
    )
    await pipe.async_run()

    recorded = list((tmp_path / "sgelog").glob("*.name"))
    assert recorded, "qsub was never invoked"


async def test_ssh_scheduler_runs_a_job_through_ssh(tmp_path, ssh_bin):
    """pipen submits through the ssh binary and collects the output."""
    pipe = _pipeline(
        tmp_path,
        "ssh",
        {"ssh": str(ssh_bin / "ssh"), "servers": ["fakeserver"]},
        "SshSim",
    )
    ok = await pipe.async_run()

    produced = sorted((tmp_path / "out").rglob("*.txt"))
    assert ok, "ssh pipeline reported failure"
    assert produced, "no output produced"
    assert produced[0].read_text().strip() == "1"


async def test_ssh_requires_servers(tmp_path, ssh_bin):
    """A missing server list is rejected when the scheduler is constructed."""
    from pipen.scheduler import SshScheduler

    with pytest.raises(ValueError, match="ssh_servers"):
        SshScheduler(ssh=str(ssh_bin / "ssh"), servers=[], workdir=tmp_path)
