import unittest

from stemreaper.legal import (
    RightsError,
    assert_youtube_license,
    assert_youtube_url,
    license_allows_reuse,
    require_attestation,
)
from stemreaper.names import slugify


class LegalTest(unittest.TestCase):
    def test_creative_commons_is_allowed(self) -> None:
        self.assertTrue(
            license_allows_reuse("Creative Commons Attribution license (reuse allowed)")
        )

    def test_standard_youtube_license_is_refused(self) -> None:
        with self.assertRaises(RightsError) as caught:
            assert_youtube_license(
                {"title": "Clipe oficial", "license": "Standard YouTube License"}
            )
        self.assertIn("Não baixei", str(caught.exception))
        self.assertIn("Clipe oficial", str(caught.exception))

    def test_missing_license_is_refused(self) -> None:
        with self.assertRaises(RightsError):
            assert_youtube_license({"title": "Sem licença"})

    def test_only_youtube_hosts(self) -> None:
        assert_youtube_url("https://youtu.be/abcdefghijk")
        assert_youtube_url("https://www.youtube.com/watch?v=abcdefghijk")
        with self.assertRaises(RightsError):
            assert_youtube_url("https://example.com/musica.wav")

    def test_attestation_is_required(self) -> None:
        with self.assertRaises(RightsError):
            require_attestation(False)
        require_attestation(True)

    def test_slug_keeps_ascii_words(self) -> None:
        self.assertEqual(slugify("Pitty - Máscara"), "Pitty_Mascara")


if __name__ == "__main__":
    unittest.main()
