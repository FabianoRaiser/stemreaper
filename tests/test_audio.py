import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from helpers import write_wav
from stemreaper.audio import wav_info


class AudioTest(unittest.TestCase):
    def test_reads_duration_and_rate(self) -> None:
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "fonte.wav"
            write_wav(path, seconds=1.5, rate=48000)
            rate, duration = wav_info(path)
        self.assertEqual(rate, 48000)
        self.assertAlmostEqual(duration, 1.5, places=3)


if __name__ == "__main__":
    unittest.main()
