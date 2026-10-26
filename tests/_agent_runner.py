"""The only file that ever touches /app (the collected artifact) at grading
time. Runs the candidate CLI as an unprivileged user, with resource limits,
and cleans up anything it leaves behind.
"""
import json
import os
import pwd
import resource
import signal
import subprocess
import sys

SOLVER_USER = "solver"
RUN_TIMEOUT_SEC = 20
MAX_CPU_SEC = 20
MAX_AS_BYTES = 1536 * 1024 * 1024  # 1.5 GiB
MAX_PROCESSES = 64
MAX_FILE_SIZE_BYTES = 64 * 1024 * 1024


def _drop_priv():
    pw = pwd.getpwnam(SOLVER_USER)
    os.setgroups([])
    os.setgid(pw.pw_gid)
    os.setuid(pw.pw_uid)
    os.chdir("/app")
    # after dropping root, also cap what the child process can do
    resource.setrlimit(resource.RLIMIT_CPU, (MAX_CPU_SEC, MAX_CPU_SEC))
    resource.setrlimit(resource.RLIMIT_AS, (MAX_AS_BYTES, MAX_AS_BYTES))
    resource.setrlimit(resource.RLIMIT_NPROC, (MAX_PROCESSES, MAX_PROCESSES))
    resource.setrlimit(resource.RLIMIT_FSIZE, (MAX_FILE_SIZE_BYTES, MAX_FILE_SIZE_BYTES))


def _open_ancestors(path):
    cur = os.path.abspath(path)
    while len(cur) > 1:
        try:
            os.chmod(cur, 0o755)
        except PermissionError:
            pass
        cur = os.path.dirname(cur)


def run_case(problem, workdir):
    """Writes `problem` to workdir/input.json, runs the candidate CLI as
    the unprivileged `solver` user, and returns the parsed OUTPUT.json (or
    raises on timeout / nonzero exit / bad JSON)."""
    in_path = os.path.join(workdir, "input.json")
    out_path = os.path.join(workdir, "output.json")
    with open(in_path, "w") as f:
        json.dump(problem, f)
    if os.path.exists(out_path):
        os.remove(out_path)
    # The workdir is normally created by pytest's tmp_path fixture (owned
    # by whoever runs pytest, typically root, with restrictive ancestor
    # directories). Open up the whole ancestor chain under /tmp so the
    # unprivileged solver user below can traverse into it, read the input
    # and write the output. These are throwaway per-test scratch
    # directories with nothing sensitive in them.
    _open_ancestors(workdir)
    os.chmod(workdir, 0o777)
    os.chmod(in_path, 0o666)

    env = {
        "PATH": "/usr/local/bin:/usr/bin:/bin",
        "PYTHONPATH": "/app",
        "HOME": "/tmp",
        "LANG": "C.UTF-8",
    }

    proc = subprocess.Popen(
        [sys.executable, "-m", "slotpool", "run", in_path, out_path],
        cwd="/app",
        env=env,
        preexec_fn=_drop_priv,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        start_new_session=True,  # own process group, so we can clean up children
    )
    try:
        stdout, stderr = proc.communicate(timeout=RUN_TIMEOUT_SEC)
    except subprocess.TimeoutExpired:
        _kill_group(proc.pid)
        proc.wait(timeout=5)
        raise TimeoutError(f"candidate did not finish within {RUN_TIMEOUT_SEC}s")
    finally:
        _kill_group(proc.pid)

    if proc.returncode != 0:
        raise RuntimeError(
            f"candidate exited {proc.returncode}\nstdout={stdout!r}\nstderr={stderr!r}"
        )
    with open(out_path) as f:
        return json.load(f)


def _kill_group(pid):
    try:
        os.killpg(pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pass
