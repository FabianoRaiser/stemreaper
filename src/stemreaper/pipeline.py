from __future__ import annotations

import shutil
import threading
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from stemreaper.audio import wav_info
from stemreaper.legal import RightsError, require_attestation
from stemreaper.names import AUDIO_EXTENSIONS, model_stems, slugify
from stemreaper.process import Cancelled, Log
from stemreaper.reaper import build_project, write_project
from stemreaper.separate import import_audio

PrepareWav = Callable[[Path], Path]
Separate = Callable[[Path, Path, str, Log, threading.Event | None], dict[str, Path]]
Download = Callable[[str, Path, Log, threading.Event | None], tuple[Path, dict]]


@dataclass
class JobResult:
    project_dir: Path
    rpp_path: Path
    title: str


def run_local(
    source: Path,
    output_dir: Path,
    *,
    model: str,
    bpm: float,
    attested: bool,
    on_line: Log,
    separate: Separate,
    cancel: threading.Event | None = None,
) -> JobResult:
    require_attestation(attested)
    model_stems(model)
    if source.suffix.lower() not in AUDIO_EXTENSIONS:
        allowed = ", ".join(sorted(AUDIO_EXTENSIONS))
        raise ValueError(f"Formato não aceito ({source.suffix or 'sem extensão'}). Use: {allowed}.")
    if not source.is_file():
        raise FileNotFoundError(f"Arquivo não encontrado: {source}")
    title = source.stem
    project_dir = _create_dir(output_dir, slugify(title))

    def prepare(audio_dir: Path) -> Path:
        dest = audio_dir / "fonte.wav"
        import_audio(source, dest, on_line, cancel)
        return dest

    try:
        return _finish(
            project_dir=project_dir,
            title=title,
            model=model,
            bpm=bpm,
            on_line=on_line,
            separate=separate,
            cancel=cancel,
            prepare_wav=prepare,
            source_note=_local_note(source),
        )
    except (RightsError, Cancelled):
        shutil.rmtree(project_dir, ignore_errors=True)
        raise


def run_youtube(
    url: str,
    output_dir: Path,
    *,
    model: str,
    bpm: float,
    attested: bool,
    on_line: Log,
    download: Download,
    separate: Separate,
    cancel: threading.Event | None = None,
) -> JobResult:
    require_attestation(attested)
    model_stems(model)
    scratch = _create_dir(output_dir, "youtube")
    info: dict = {}

    def prepare(audio_dir: Path) -> Path:
        on_line("Lendo a licença do vídeo antes de baixar...")
        wav, found = download(url, audio_dir, on_line, cancel)
        info.update(found)
        return wav

    try:
        result = _finish(
            project_dir=scratch,
            title=(info.get("title") or "").strip(),
            model=model,
            bpm=bpm,
            on_line=on_line,
            separate=separate,
            cancel=cancel,
            prepare_wav=prepare,
            source_note="",
            note_after=lambda: _youtube_note(url, info),
            title_after=lambda: (info.get("title") or "youtube").strip() or "youtube",
        )
    except (RightsError, Cancelled):
        shutil.rmtree(scratch, ignore_errors=True)
        raise

    project_dir = _rename_project(scratch, slugify(result.title))
    return JobResult(
        project_dir=project_dir,
        rpp_path=project_dir / "MultiTracks.RPP",
        title=result.title,
    )


def _finish(
    *,
    project_dir: Path,
    title: str,
    model: str,
    bpm: float,
    on_line: Log,
    separate: Separate,
    cancel: threading.Event | None,
    prepare_wav: PrepareWav,
    source_note: str,
    note_after: Callable[[], str] | None = None,
    title_after: Callable[[], str] | None = None,
) -> JobResult:
    _check_cancel(cancel)
    wav_path = prepare_wav(project_dir / "audio")
    if title_after is not None:
        title = title_after()
    on_line("Separando os stems com o Demucs. Isso pode demorar.")
    stems = separate(wav_path, project_dir / "stems", model, on_line, cancel)
    _check_cancel(cancel)

    sample_rate, duration = wav_info(wav_path)
    project = build_project(
        title=title,
        bpm=bpm,
        sample_rate=sample_rate,
        duration=duration,
        stems={name: _relative(project_dir, path) for name, path in stems.items()},
        mix_path=_relative(project_dir, wav_path),
    )
    rpp_path = project_dir / "MultiTracks.RPP"
    write_project(rpp_path, project)
    note = note_after() if note_after is not None else source_note
    (project_dir / "FONTE.txt").write_text(
        _fonte_text(title, model, bpm, note),
        encoding="utf-8",
    )
    on_line(f"Projeto pronto: {rpp_path}")
    return JobResult(project_dir=project_dir, rpp_path=rpp_path, title=title)


def _local_note(source: Path) -> str:
    return (
        "Origem: arquivo local.\n"
        f"Arquivo informado: {source}\n"
        "Uso: quem gerou o projeto declarou ter direito de separar este áudio.\n"
    )


def _youtube_note(url: str, info: dict) -> str:
    channel = info.get("uploader") or info.get("channel") or ""
    return (
        "Origem: YouTube, somente porque a licença informada é Creative Commons.\n"
        f"URL: {url}\n"
        f"Título: {info.get('title') or ''}\n"
        f"Canal: {channel}\n"
        f"Licença: {info.get('license') or ''}\n"
        "Atribua o autor ao reutilizar, como a licença Creative Commons pede.\n"
    )


def _fonte_text(title: str, model: str, bpm: float, note: str) -> str:
    return (
        f"Projeto: {title}\n"
        "Gerado pelo StemReaper.\n"
        f"Modelo Demucs: {model}\n"
        f"Click: {bpm:g} BPM, 4/4.\n"
        "A track “Mix original” entra muda, para comparar com os stems.\n\n"
        f"{note}"
    )


def _relative(root: Path, path: Path) -> str:
    return path.resolve().relative_to(root.resolve()).as_posix()


def _create_dir(parent: Path, slug: str) -> Path:
    path = _free_path(parent, slug)
    path.mkdir(parents=True)
    return path


def _rename_project(current: Path, slug: str) -> Path:
    if _name_matches(current.name, slug):
        return current
    target = _free_path(current.parent, slug)
    current.rename(target)
    return target


def _name_matches(name: str, slug: str) -> bool:
    if name == slug:
        return True
    prefix = f"{slug}_"
    return name.startswith(prefix) and name[len(prefix) :].isdigit()


def _free_path(parent: Path, slug: str) -> Path:
    parent.mkdir(parents=True, exist_ok=True)
    candidate = parent / slug
    if not candidate.exists():
        return candidate
    for index in range(2, 1000):
        numbered = parent / f"{slug}_{index}"
        if not numbered.exists():
            return numbered
    raise RuntimeError(f"Já existem muitas pastas chamadas {slug}.")


def _check_cancel(cancel: threading.Event | None) -> None:
    if cancel is not None and cancel.is_set():
        raise Cancelled()
