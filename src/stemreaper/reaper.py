from __future__ import annotations

import uuid
from pathlib import Path

from stemreaper.names import TRACK_COLORS, TRACK_NAMES, ordered_stems


def build_project(
    *,
    title: str,
    bpm: float,
    sample_rate: int,
    duration: float,
    stems: dict[str, str],
    mix_path: str,
) -> str:
    """Monta um .rpp no formato que o Reaper 7 abre.

    Os caminhos são relativos ao arquivo do projeto, com barra normal,
    para o mesmo projeto abrir no Linux, no Windows e no Mac.
    """
    if bpm <= 0:
        raise ValueError("O BPM precisa ser maior que zero.")
    if duration <= 0:
        raise ValueError("A duração do áudio precisa ser maior que zero.")
    if not stems:
        raise ValueError("Não há stems para colocar nas tracks.")

    length = _seconds(duration)
    tempo = _seconds(bpm)
    safe_title = title.replace("|", "/").replace("\n", " ").replace('"', "'")
    lines = [
        '<REAPER_PROJECT 0.1 "7.85" 0',
        "  <NOTES 0 2",
        f"    |{safe_title}",
        "    |Gerado pelo StemReaper. Leia FONTE.txt.",
        "  >",
        "  RIPPLE 0 0",
        "  GROUPOVERRIDE 0 0 0 0",
        "  AUTOXFADE 129",
        "  ENVATTACH 3",
        "  POOLEDENVATTACH 0",
        "  MIXERUIFLAGS 11 48 0",
        "  PEAKGAIN 1",
        "  FEEDBACK 0",
        "  PANLAW 1",
        "  PROJOFFS 0 0 0",
        "  MAXPROJLEN 0 0",
        "  GRID 3199 8 1 8 1 0 0 0",
        "  TIMEMODE 1 5 -1 30 0 0 -1 0",
        "  PANMODE 3",
        "  PANLAWFLAGS 3",
        "  CURSOR 0",
        "  ZOOM 100 0 0",
        "  VZOOMEX 6 0",
        "  USE_REC_CFG 0",
        "  RECMODE 1",
        "  SMPTESYNC 0 30 100 40 1000 300 0 0 1 0 0",
        "  LOOP 0",
        "  LOOPGRAN 0 4",
        '  RECORD_PATH "Media" ""',
        '  RENDER_FILE ""',
        '  RENDER_PATTERN ""',
        "  RENDER_FMT 0 2 0",
        "  RENDER_1X 0 0",
        "  RENDER_RANGE 1 0 0 0 1000",
        "  RENDER_RESAMPLE 3 0 1",
        "  RENDER_ADDTOPROJ 0",
        "  RENDER_STEMS 0",
        "  RENDER_DITHER 0",
        "  RENDER_TRIM 0.000001 0.000001 0 0",
        "  TIMELOCKMODE 1",
        "  TEMPOENVLOCKMODE 1",
        "  ITEMMIX 1",
        "  DEFPITCHMODE 589824 0",
        "  TAKELANE 1",
        f"  SAMPLERATE {sample_rate} 0 0",
        "  LOCK 1",
        "  GLOBAL_AUTO -1",
        f"  TEMPO {tempo} 4 4 0",
        "  PLAYRATE 1 0 0.25 4",
        "  SELECTION 0 0",
        "  SELECTION2 0 0",
        "  MASTERAUTOMODE 0",
        "  MASTERTRACKHEIGHT 0 0",
        "  MASTERPEAKCOL 16576",
        "  MASTERMUTESOLO 0",
        "  MASTERTRACKVIEW 0 0.6667 0.5 0.5 0 0 0 0 0 0 0 0 0 0 1",
        "  MASTERHWOUT 0 0 1 0 0 0 0 -1",
        "  MASTER_NCH 2 2",
        "  MASTER_VOLUME 1 0 -1 -1 1",
        "  MASTER_PANMODE 3",
        "  MASTER_PANLAWFLAGS 3",
        "  MASTER_FX 1",
        f"  MASTER_TRACKID {_guid()}",
        "  MASTER_SEL 0",
        "  <MASTERFXLIST",
        "    SHOW 0",
        "    LASTSEL 0",
        "    DOCKED 0",
        "  >",
        "  <TEMPOENVEX",
        f"    EGUID {_guid()}",
        "    ACT 0 -1",
        "    VIS 1 0 1",
        "    LANEHEIGHT 0 0",
        "    ARM 0",
        "    DEFSHAPE 1 -1 -1",
        "  >",
        "  <PROJBAY",
        "  >",
        _click_track(length, tempo),
    ]

    item_id = 2
    for stem in ordered_stems(list(stems)):
        lines.append(
            _audio_track(
                name=TRACK_NAMES.get(stem, stem.title()),
                item_name=f"{stem}.wav",
                relative_path=stems[stem],
                length=length,
                item_id=item_id,
                color=TRACK_COLORS.get(stem, 16576),
                muted=False,
            )
        )
        item_id += 1

    lines.append(
        _audio_track(
            name="Mix original",
            item_name="fonte.wav",
            relative_path=mix_path,
            length=length,
            item_id=item_id,
            color=12632256,
            muted=True,
        )
    )
    lines.append(">")
    project = "\n".join(lines) + "\n"
    _reject_absolute_media(project)
    return project


def write_project(path: Path, contents: str) -> None:
    path.write_text(contents, encoding="utf-8", newline="\n")


def _click_track(length: str, tempo: str) -> str:
    track_id = _guid()
    return "\n".join(
        [
            f"  <TRACK {track_id}",
            "    NAME Click",
            "    PEAKCOL 8421504",
            "    BEAT -1",
            "    AUTOMODE 0",
            "    PANLAWFLAGS 3",
            "    VOLPAN 1 0 -1 -1 1",
            "    MUTESOLO 0 0 0",
            "    IPHASE 0",
            "    PLAYOFFS 0 1",
            "    ISBUS 0 0",
            "    BUSCOMP 0 0 0 0 0",
            "    SHOWINMIX 1 0.6667 0.5 1 0.5 0 0 0 0",
            "    FIXEDLANES 9 0 0 0 0",
            "    LANEREC -1 -1 -1 0",
            "    SEL 0",
            "    REC 0 0 1 0 0 0 0 0",
            "    VU 64",
            "    TRACKHEIGHT 0 0 0 0 0 0 0",
            "    INQ 0 0 0 0.5 100 0 0 100",
            "    NCHAN 2",
            "    FX 1",
            f"    TRACKID {track_id}",
            "    PERF 0",
            "    MIDIOUT -1 -1",
            "    MAINSEND 1 0",
            "    <FXCHAIN",
            "      SHOW 0",
            "      LASTSEL 0",
            "      DOCKED 0",
            "    >",
            "    <ITEM",
            "      POSITION 0",
            "      SNAPOFFS 0",
            f"      LENGTH {length}",
            "      LOOP 1",
            "      ALLTAKES 0",
            "      FADEIN 1 0 0 1 0 0 0 1 0 0 1 0 0",
            "      FADEOUT 1 0.01 0 1 0 0 0 1 0 0 1 0 0",
            "      MUTE 0 0",
            "      SEL 0",
            f"      IGUID {_guid()}",
            "      IID 1",
            '      NAME "Click source"',
            "      VOLPAN 1 0 1 -1",
            "      SOFFS 0",
            "      PLAYRATE 1 1 0 -1 0 0.0025",
            "      CHANMODE 0",
            f"      GUID {_guid()}",
            "      <SOURCE CLICK",
            "        AUTO 1 0",
            f"        BPM {tempo}",
            "        BPI 4 4",
            "        VOL 0.5 0.25",
            "        BEATLEN 4",
            "        FREQ 1760 880 1",
            '        SAMPLES "" "" "" ""',
            "        SPLIGNORE 0 0",
            '        SPLDEF 2 660 "" 0 ""',
            '        SPLDEF 3 440 "" 0 ""',
            "        PATTERN 0 169",
            "        PATTERNSTR ABBB",
            "        MULT 1",
            "      >",
            "    >",
            "  >",
        ]
    )


def _audio_track(
    *,
    name: str,
    item_name: str,
    relative_path: str,
    length: str,
    item_id: int,
    color: int,
    muted: bool,
) -> str:
    track_id = _guid()
    mute = 1 if muted else 0
    media = _relative_media_path(relative_path)
    return "\n".join(
        [
            f"  <TRACK {track_id}",
            f"    NAME {_quote(name)}",
            f"    PEAKCOL {color}",
            "    BEAT -1",
            "    AUTOMODE 0",
            "    PANLAWFLAGS 3",
            "    VOLPAN 1 0 -1 -1 1",
            f"    MUTESOLO {mute} 0 0",
            "    IPHASE 0",
            "    PLAYOFFS 0 1",
            "    ISBUS 0 0",
            "    BUSCOMP 0 0 0 0 0",
            "    SHOWINMIX 1 0.6667 0.5 1 0.5 0 0 0 0",
            "    FIXEDLANES 9 0 0 0 0",
            "    LANEREC -1 -1 -1 0",
            "    SEL 0",
            "    REC 0 0 1 0 0 0 0 0",
            "    VU 64",
            "    TRACKHEIGHT 0 0 0 0 0 0 0",
            "    INQ 0 0 0 0.5 100 0 0 100",
            "    NCHAN 2",
            "    FX 1",
            f"    TRACKID {track_id}",
            "    PERF 0",
            "    MIDIOUT -1 -1",
            "    MAINSEND 1 0",
            "    <FXCHAIN",
            "      SHOW 0",
            "      LASTSEL 0",
            "      DOCKED 0",
            "    >",
            "    <ITEM",
            "      POSITION 0",
            "      SNAPOFFS 0",
            f"      LENGTH {length}",
            "      LOOP 1",
            "      ALLTAKES 0",
            "      FADEIN 1 0.01 0 1 0 0 0 1 0 0 1 0 0",
            "      FADEOUT 1 0.01 0 1 0 0 0 1 0 0 1 0 0",
            "      MUTE 0 0",
            "      BEAT 0",
            "      SEL 0",
            f"      IGUID {_guid()}",
            f"      IID {item_id}",
            f"      NAME {_quote(item_name)}",
            "      VOLPAN 1 0 1 -1",
            "      SOFFS 0",
            "      PLAYRATE 1 1 0 -1 0 0.0025",
            "      CHANMODE 0",
            f"      GUID {_guid()}",
            "      <SOURCE WAVE",
            f"        FILE {_quote(media)}",
            "      >",
            "    >",
            "  >",
        ]
    )


def _relative_media_path(path: str) -> str:
    media = path.replace("\\", "/")
    if media.startswith("/") or (len(media) > 2 and media[1] == ":"):
        raise ValueError(f"O projeto do Reaper só aceita caminho relativo: {path}")
    return media


def _reject_absolute_media(project: str) -> None:
    for line in project.splitlines():
        stripped = line.strip()
        if stripped.startswith("FILE ") and ('FILE "/' in stripped or "FILE \"C:" in stripped):
            raise ValueError("O .rpp ficou com caminho absoluto.")


def _quote(value: str) -> str:
    cleaned = value.replace("\\", "/").replace('"', "'").replace("\n", " ")
    return f'"{cleaned}"'


def _guid() -> str:
    return "{" + str(uuid.uuid4()).upper() + "}"


def _seconds(value: float) -> str:
    return f"{value:.6f}".rstrip("0").rstrip(".")
