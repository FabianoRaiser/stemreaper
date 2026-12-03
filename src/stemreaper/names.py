from __future__ import annotations

import re
import unicodedata

_PREFERRED_ORDER = ("vocals", "guitar", "bass", "drums", "piano", "other")

MODELS: dict[str, dict[str, object]] = {
    "htdemucs_6s": {
        "label": "6 stems — voz, guitarra, baixo, bateria, piano e resto",
        "stems": ["vocals", "guitar", "bass", "drums", "piano", "other"],
    },
    "htdemucs": {
        "label": "4 stems — voz, bateria, baixo e resto",
        "stems": ["vocals", "drums", "bass", "other"],
    },
}

TRACK_NAMES = {
    "vocals": "Vocals",
    "guitar": "Guitar",
    "bass": "Bass",
    "drums": "Drums",
    "piano": "Piano",
    "other": "Other",
}

# COLORREF do Reaper (0x00BBGGRR), uma cor por stem.
TRACK_COLORS = {
    "vocals": 255,
    "guitar": 33023,
    "bass": 16711680,
    "drums": 65280,
    "piano": 8388736,
    "other": 8421504,
}

AUDIO_EXTENSIONS = {".wav", ".flac", ".mp3", ".ogg", ".m4a", ".aac", ".aif", ".aiff"}


def model_stems(model: str) -> list[str]:
    try:
        stems = MODELS[model]["stems"]
    except KeyError as exc:
        known = ", ".join(MODELS)
        raise ValueError(f"Modelo desconhecido: {model}. Use um destes: {known}.") from exc
    return list(stems)


def ordered_stems(names: list[str]) -> list[str]:
    rank = {name: index for index, name in enumerate(_PREFERRED_ORDER)}
    return sorted(names, key=lambda name: rank.get(name, len(rank)))


def slugify(name: str) -> str:
    normalized = unicodedata.normalize("NFKD", name)
    ascii_name = "".join(char for char in normalized if not unicodedata.combining(char))
    slug = re.sub(r"[^A-Za-z0-9]+", "_", ascii_name).strip("_")
    return (slug[:80] or "projeto")
