"""Worker startup tests.

Prove that the worker module imports, that its ``--check`` startup mode exits 0
(the required worker import/start smoke check), and that the startup output leaks
no secrets or connection strings.
"""

import subprocess
import sys

import app.worker as worker


def test_worker_module_imports():
    assert callable(worker.main)


def test_check_mode_exits_zero(capsys):
    exit_code = worker.main(["--check"])
    assert exit_code == 0
    out = capsys.readouterr().out
    assert worker.WORKER_NAME in out


def test_startup_output_has_no_secrets(capsys):
    worker.main(["--check"])
    out = capsys.readouterr().out.lower()
    for leaked in (
        "secret",
        "password",
        "access_key",
        "s3_",
        "redis://",
        "postgres://",
        "postgresql://",
        "amqp://",
        "database_url",
    ):
        assert leaked not in out


def test_check_mode_subprocess_exits_zero():
    result = subprocess.run(
        [sys.executable, "-m", "app.worker", "--check"],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    assert worker.WORKER_NAME in result.stdout
