"""تشغيل أوامر البناء والاختبار في عملية منفصلة مع حد زمني."""
from __future__ import annotations

import subprocess
import time
from pathlib import Path


def run_command(argv: list[str], cwd: Path, timeout: float = 60.0) -> dict:
    started = time.monotonic()
    try:
        proc = subprocess.run(argv, cwd=str(cwd), capture_output=True, text=True,
                              timeout=timeout)
        returncode, stdout, stderr = proc.returncode, proc.stdout, proc.stderr
        timed_out = False
    except FileNotFoundError as exc:
        returncode, stdout, stderr, timed_out = 127, "", f"{exc}", False
    except subprocess.TimeoutExpired as exc:
        returncode = -9
        stdout = exc.stdout or ""
        stderr = (exc.stderr or "") + "\n[timeout]"
        timed_out = True
    return {
        "argv": argv,
        "command": " ".join(argv),
        "returncode": returncode,
        "stdout": stdout,
        "stderr": stderr,
        "duration_ms": round((time.monotonic() - started) * 1000, 1),
        "timed_out": timed_out,
    }
