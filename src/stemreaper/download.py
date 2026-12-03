from __future__ import annotations

import json
import subprocess
import threading
from pathlib import Path

from stemreaper.legal import assert_youtube_license, assert_youtube_url
from stemreaper.process import Log, require_tool, run_command


def probe_youtube(url: str) -> dict:
    assert_youtube_url(url)
    yt_dlp = require_tool("yt-dlp", "Instale com: pip install -e .")
    result = subprocess.run(
        [
            yt_dlp,
            "--dump-single-json",
            "--skip-download",
            "--no-playlist",
            "--no-warnings",
            url,
        ],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        detail = result.stderr.strip() or "yt-dlp não conseguiu ler o vídeo"
        raise RuntimeError(detail)
    try:
        info = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise RuntimeError("A resposta do yt-dlp não veio em JSON.") from exc
    assert_youtube_license(info)
    return info


def download_command(url: str, dest_dir: Path) -> list[str]:
    yt_dlp = require_tool("yt-dlp", "Instale com: pip install -e .")
    return [
        yt_dlp,
        "--no-playlist",
        "--no-warnings",
        "-f",
        "ba/b",
        "-x",
        "--audio-format",
        "wav",
        "-o",
        str(dest_dir / "fonte.%(ext)s"),
        url,
    ]


def download_cc_wav(
    url: str,
    dest_dir: Path,
    on_line: Log,
    cancel: threading.Event | None = None,
) -> tuple[Path, dict]:
    """Baixa um WAV só depois de confirmar licença Creative Commons."""
    info = probe_youtube(url)
    dest_dir.mkdir(parents=True, exist_ok=True)
    require_tool("ffmpeg", "Instale o ffmpeg pelo gerenciador de pacotes do sistema.")
    run_command(download_command(url, dest_dir), on_line, cancel)
    wavs = sorted(dest_dir.glob("fonte.wav"))
    if not wavs:
        raise RuntimeError("O yt-dlp terminou sem gerar fonte.wav.")
    return wavs[0], info
