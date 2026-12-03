import json
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from stemreaper.download import download_cc_wav, download_command
from stemreaper.legal import RightsError


class DownloadPolicyTest(unittest.TestCase):
    def test_command_is_one_public_video_as_wav(self) -> None:
        with patch("stemreaper.download.require_tool", side_effect=lambda name, _hint: name):
            command = download_command("https://youtu.be/abcdefghijk", Path("/tmp/audio"))
        joined = " ".join(command)
        self.assertIn("--no-playlist", command)
        self.assertIn("--audio-format", command)
        self.assertIn("wav", command)
        self.assertNotIn("cookies", joined)
        self.assertNotIn("--username", command)

    def test_standard_license_never_starts_the_download(self) -> None:
        info = {"title": "Clipe oficial", "license": "Standard YouTube License"}
        completed = subprocess.CompletedProcess([], 0, json.dumps(info), "")
        with TemporaryDirectory() as tmp:
            with (
                patch("stemreaper.download.require_tool", side_effect=lambda name, _hint: name),
                patch("stemreaper.download.subprocess.run", return_value=completed) as probe,
                patch("stemreaper.download.run_command") as downloader,
            ):
                with self.assertRaises(RightsError):
                    download_cc_wav(
                        "https://www.youtube.com/watch?v=abcdefghijk",
                        Path(tmp),
                        lambda _line: None,
                    )
        probe.assert_called_once()
        self.assertIn("--skip-download", probe.call_args.args[0])
        downloader.assert_not_called()

    def test_creative_commons_video_can_be_downloaded(self) -> None:
        info = {
            "title": "Estudo aberto",
            "uploader": "Autora",
            "license": "Creative Commons Attribution license (reuse allowed)",
        }
        completed = subprocess.CompletedProcess([], 0, json.dumps(info), "")

        def fake_download(command, _on_line, _cancel=None) -> None:
            output = Path(command[command.index("-o") + 1])
            (output.parent / "fonte.wav").write_bytes(b"wav")

        with TemporaryDirectory() as tmp:
            with (
                patch("stemreaper.download.require_tool", side_effect=lambda name, _hint: name),
                patch("stemreaper.download.subprocess.run", return_value=completed),
                patch("stemreaper.download.run_command", side_effect=fake_download),
            ):
                wav, found = download_cc_wav(
                    "https://www.youtube.com/watch?v=abcdefghijk",
                    Path(tmp),
                    lambda _line: None,
                )
        self.assertEqual(wav.name, "fonte.wav")
        self.assertIn("Creative Commons", found["license"])


if __name__ == "__main__":
    unittest.main()
