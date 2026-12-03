from __future__ import annotations

import argparse
import sys
import threading

from stemreaper.download import download_cc_wav
from stemreaper.legal import ATTESTATION, RightsError
from stemreaper.names import MODELS
from stemreaper.pipeline import run_local, run_youtube
from stemreaper.process import Cancelled
from stemreaper.separate import separate


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="stemreaper",
        description=(
            "Separa stems com o Demucs e monta um projeto do Reaper. "
            "Arquivo local com direito de uso, ou YouTube só em Creative Commons."
        ),
    )
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--arquivo", help="WAV, FLAC ou MP3 que você tem direito de usar")
    source.add_argument("--youtube", help="Link de um vídeo do YouTube em Creative Commons")
    parser.add_argument("--saida", required=True, help="Pasta onde o projeto será criado")
    parser.add_argument(
        "--modelo",
        default="htdemucs_6s",
        choices=sorted(MODELS),
        help="Modelo do Demucs. Padrão: 6 stems",
    )
    parser.add_argument("--bpm", type=float, default=120, help="Andamento do click. Padrão: 120")
    parser.add_argument(
        "--confirmo-direitos",
        action="store_true",
        help=ATTESTATION,
    )
    args = parser.parse_args(argv)

    from pathlib import Path

    try:
        if args.youtube:
            result = run_youtube(
                args.youtube,
                Path(args.saida),
                model=args.modelo,
                bpm=args.bpm,
                attested=args.confirmo_direitos,
                on_line=print,
                download=download_cc_wav,
                separate=separate,
                cancel=threading.Event(),
            )
        else:
            result = run_local(
                Path(args.arquivo),
                Path(args.saida),
                model=args.modelo,
                bpm=args.bpm,
                attested=args.confirmo_direitos,
                on_line=print,
                separate=separate,
                cancel=threading.Event(),
            )
    except (RightsError, Cancelled, RuntimeError, ValueError, FileNotFoundError) as exc:
        print(str(exc), file=sys.stderr)
        return 2 if isinstance(exc, RightsError) else 1

    print(result.rpp_path)
    return 0
