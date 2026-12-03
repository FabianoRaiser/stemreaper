from __future__ import annotations

import struct
import subprocess
from pathlib import Path


def wav_info(path: Path) -> tuple[int, float]:
    """Retorna (sample rate, duração em segundos)."""
    try:
        return _wav_header_info(path)
    except (OSError, ValueError):
        return _ffprobe_info(path)


def _wav_header_info(path: Path) -> tuple[int, float]:
    with path.open("rb") as handle:
        if handle.read(4) != b"RIFF":
            raise ValueError("não é RIFF")
        handle.read(4)
        if handle.read(4) != b"WAVE":
            raise ValueError("não é WAVE")

        rate = channels = bits = None
        data_size = None
        while True:
            header = handle.read(8)
            if len(header) < 8:
                break
            chunk_id, size = struct.unpack("<4sI", header)
            if chunk_id == b"fmt ":
                payload = handle.read(size)
                if size % 2:
                    handle.read(1)
                if len(payload) < 16:
                    raise ValueError("chunk fmt curto")
                _fmt, channels, rate, _byte_rate, _align, bits = struct.unpack(
                    "<HHIIHH", payload[:16]
                )
            elif chunk_id == b"data":
                data_size = size
                break
            else:
                handle.seek(size + (size % 2), 1)

        if not rate or not channels or not bits or data_size is None:
            raise ValueError("cabeçalho WAV incompleto")
        frame_size = channels * (bits // 8)
        if frame_size <= 0:
            raise ValueError("frame WAV inválido")
        return rate, data_size / frame_size / rate


def _ffprobe_info(path: Path) -> tuple[int, float]:
    command = [
        "ffprobe",
        "-v",
        "error",
        "-select_streams",
        "a:0",
        "-show_entries",
        "stream=sample_rate",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=0",
        str(path),
    ]
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode != 0:
        detail = result.stderr.strip() or "ffprobe falhou"
        raise RuntimeError(f"Não consegui ler a duração de {path.name}: {detail}")

    rate = None
    duration = None
    for line in result.stdout.splitlines():
        if line.startswith("sample_rate="):
            rate = int(line.split("=", 1)[1])
        elif line.startswith("duration="):
            duration = float(line.split("=", 1)[1])
    if not rate or not duration or duration <= 0:
        raise RuntimeError(f"Não consegui ler a duração de {path.name}.")
    return rate, duration
