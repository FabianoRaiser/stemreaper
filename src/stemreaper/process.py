from __future__ import annotations

import shutil
import subprocess
import threading
from collections.abc import Callable


class Cancelled(Exception):
    """O usuário interrompeu o trabalho."""


Log = Callable[[str], None]


def require_tool(name: str, hint: str) -> str:
    found = shutil.which(name)
    if not found:
        raise RuntimeError(f"Não encontrei “{name}” no PATH. {hint}")
    return found


def run_command(
    command: list[str],
    on_line: Log,
    cancel: threading.Event | None = None,
) -> None:
    if cancel is not None and cancel.is_set():
        raise Cancelled()

    process = subprocess.Popen(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    assert process.stdout is not None
    try:
        for line in process.stdout:
            text = line.rstrip()
            if text:
                on_line(text)
            if cancel is not None and cancel.is_set():
                process.terminate()
                raise Cancelled()
        code = process.wait()
    finally:
        if process.poll() is None:
            process.kill()
            process.wait()

    if cancel is not None and cancel.is_set():
        raise Cancelled()
    if code != 0:
        program = command[0]
        raise RuntimeError(f"O comando “{program}” terminou com erro ({code}).")
