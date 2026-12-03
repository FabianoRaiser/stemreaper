from __future__ import annotations

import shutil
import threading
from pathlib import Path

from stemreaper.names import AUDIO_EXTENSIONS, model_stems
from stemreaper.process import Log, require_tool, run_command


def import_audio(
    source: Path,
    dest: Path,
    on_line: Log,
    cancel: threading.Event | None = None,
) -> None:
    if not source.is_file():
        raise FileNotFoundError(f"Arquivo não encontrado: {source}")
    if source.suffix.lower() not in AUDIO_EXTENSIONS:
        allowed = ", ".join(sorted(AUDIO_EXTENSIONS))
        raise ValueError(f"Formato não aceito ({source.suffix}). Use: {allowed}.")

    dest.parent.mkdir(parents=True, exist_ok=True)
    if source.suffix.lower() == ".wav":
        shutil.copy2(source, dest)
        on_line(f"Áudio copiado para {dest.name}.")
        return

    ffmpeg = require_tool(
        "ffmpeg",
        "Instale o ffmpeg pelo gerenciador de pacotes do sistema.",
    )
    on_line("Convertendo o áudio para WAV...")
    run_command(
        [ffmpeg, "-y", "-i", str(source), "-vn", "-acodec", "pcm_s16le", str(dest)],
        on_line,
        cancel,
    )


def separate(
    wav: Path,
    stems_root: Path,
    model: str,
    on_line: Log,
    cancel: threading.Event | None = None,
) -> dict[str, Path]:
    expected = model_stems(model)
    demucs = require_tool(
        "demucs",
        'Instale o separador com: pip install -e ".[separate]"',
    )
    stems_root.mkdir(parents=True, exist_ok=True)
    run_command([demucs, "-n", model, "-o", str(stems_root), str(wav)], on_line, cancel)

    folder = _stem_folder(stems_root, model, wav.stem)
    found: dict[str, Path] = {}
    missing: list[str] = []
    for name in expected:
        path = folder / f"{name}.wav"
        if path.is_file():
            found[name] = path
        else:
            missing.append(name)
    if missing:
        raise RuntimeError(
            "O Demucs não gerou estes stems: " + ", ".join(missing) + f" em {folder}."
        )
    return found


def _stem_folder(stems_root: Path, model: str, wav_stem: str) -> Path:
    direct = stems_root / model / wav_stem
    if direct.is_dir():
        return direct
    matches = [path.parent for path in (stems_root / model).glob("*/vocals.wav")]
    if len(matches) == 1:
        return matches[0]
    raise RuntimeError(f"Não encontrei a pasta de stems em {stems_root / model}.")
