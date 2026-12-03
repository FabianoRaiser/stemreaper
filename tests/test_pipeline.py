import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from helpers import write_wav
from stemreaper.legal import RightsError
from stemreaper.names import model_stems
from stemreaper.pipeline import run_local, run_youtube


def fake_separate(wav: Path, stems_root: Path, model: str, on_line, _cancel=None):
    folder = stems_root / model / wav.stem
    folder.mkdir(parents=True)
    found = {}
    for name in model_stems(model):
        dest = folder / f"{name}.wav"
        dest.write_bytes(wav.read_bytes())
        found[name] = dest
    on_line("stems de teste")
    return found


class PipelineTest(unittest.TestCase):
    def test_local_file_builds_a_reaper_project(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "ensaio.wav"
            write_wav(source, seconds=1.0, rate=44100)
            result = run_local(
                source,
                root / "saida",
                model="htdemucs_6s",
                bpm=100,
                attested=True,
                on_line=lambda _line: None,
                separate=fake_separate,
            )
            self.assertTrue(result.rpp_path.is_file())
            text = result.rpp_path.read_text(encoding="utf-8")
            fonte = (result.project_dir / "FONTE.txt").read_text(encoding="utf-8")
            self.assertIn('FILE "audio/fonte.wav"', text)
            self.assertIn('FILE "stems/htdemucs_6s/fonte/vocals.wav"', text)
            self.assertIn("BPM 100", text)
            self.assertIn("arquivo local", fonte)
            self.assertNotIn('FILE "/', text)

    def test_refuses_local_file_without_attestation(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "ensaio.wav"
            write_wav(source)
            with self.assertRaises(RightsError):
                run_local(
                    source,
                    root / "saida",
                    model="htdemucs",
                    bpm=120,
                    attested=False,
                    on_line=lambda _line: None,
                    separate=fake_separate,
                )
            self.assertFalse((root / "saida").exists())

    def test_youtube_rights_error_leaves_no_folder(self) -> None:
        def refuse(_url, _dest, _on_line, _cancel=None):
            raise RightsError("Não baixei este vídeo.")

        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            with self.assertRaises(RightsError):
                run_youtube(
                    "https://www.youtube.com/watch?v=abcdefghijk",
                    root / "saida",
                    model="htdemucs_6s",
                    bpm=120,
                    attested=True,
                    on_line=lambda _line: None,
                    download=refuse,
                    separate=fake_separate,
                )
            self.assertFalse((root / "saida" / "youtube").exists())

    def test_creative_commons_download_is_renamed_from_the_title(self) -> None:
        def allow(_url, dest, _on_line, _cancel=None):
            dest.mkdir(parents=True, exist_ok=True)
            wav = dest / "fonte.wav"
            write_wav(wav)
            return wav, {
                "title": "Peça em Creative Commons",
                "uploader": "Autora",
                "license": "Creative Commons Attribution license (reuse allowed)",
            }

        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            result = run_youtube(
                "https://youtu.be/abcdefghijk",
                root / "saida",
                model="htdemucs",
                bpm=88,
                attested=True,
                on_line=lambda _line: None,
                download=allow,
                separate=fake_separate,
            )
            fonte = (result.project_dir / "FONTE.txt").read_text(encoding="utf-8")
            self.assertEqual(result.project_dir.name, "Peca_em_Creative_Commons")
            self.assertIn("Autora", fonte)
            self.assertIn("Creative Commons", fonte)
            self.assertTrue(result.rpp_path.is_file())
            self.assertFalse((root / "saida" / "youtube").exists())


if __name__ == "__main__":
    unittest.main()
