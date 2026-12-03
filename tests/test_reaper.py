import unittest

from stemreaper.reaper import build_project


class ReaperProjectTest(unittest.TestCase):
    def test_tracks_follow_the_band_layout(self) -> None:
        project = build_project(
            title='Ensaio "sala"',
            bpm=96,
            sample_rate=44100,
            duration=12.5,
            stems={
                "other": "stems/htdemucs_6s/fonte/other.wav",
                "vocals": "stems/htdemucs_6s/fonte/vocals.wav",
                "drums": "stems/htdemucs_6s/fonte/drums.wav",
                "piano": "stems/htdemucs_6s/fonte/piano.wav",
                "bass": "stems/htdemucs_6s/fonte/bass.wav",
                "guitar": "stems/htdemucs_6s/fonte/guitar.wav",
            },
            mix_path="audio/fonte.wav",
        )
        names = [
            line.strip()
            for line in project.splitlines()
            if line.startswith("    NAME ")
        ]
        self.assertEqual(
            names,
            [
                "NAME Click",
                'NAME "Vocals"',
                'NAME "Guitar"',
                'NAME "Bass"',
                'NAME "Drums"',
                'NAME "Piano"',
                'NAME "Other"',
                'NAME "Mix original"',
            ],
        )
        self.assertIn("LENGTH 12.5", project)
        self.assertIn("TEMPO 96 4 4 0", project)
        self.assertIn("BPM 96", project)
        self.assertIn('FILE "audio/fonte.wav"', project)
        self.assertIn('FILE "stems/htdemucs_6s/fonte/guitar.wav"', project)
        self.assertNotIn('FILE "/', project)
        self.assertEqual(project.count("MUTESOLO 1 0 0"), 1)
        self.assertIn("Ensaio 'sala'", project)

    def test_four_stem_model_skips_guitar_and_piano(self) -> None:
        project = build_project(
            title="Demo",
            bpm=120,
            sample_rate=44100,
            duration=2,
            stems={
                "vocals": "stems/htdemucs/fonte/vocals.wav",
                "drums": "stems/htdemucs/fonte/drums.wav",
                "bass": "stems/htdemucs/fonte/bass.wav",
                "other": "stems/htdemucs/fonte/other.wav",
            },
            mix_path="audio/fonte.wav",
        )
        self.assertNotIn("Guitar", project)
        self.assertNotIn("Piano", project)

    def test_absolute_path_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            build_project(
                title="Demo",
                bpm=120,
                sample_rate=44100,
                duration=2,
                stems={"vocals": "/tmp/vocals.wav"},
                mix_path="audio/fonte.wav",
            )


if __name__ == "__main__":
    unittest.main()
