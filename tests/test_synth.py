import tempfile
import unittest
import wave
from pathlib import Path

from abel_speech import synthesize
from abel_speech.engine import grapheme_to_phonemes, normalize_text, text_to_phonemes


class AbelSpeechTests(unittest.TestCase):
    def test_normalize_text(self):
        self.assertEqual(normalize_text("  HELLO,   Abel! "), "hello, abel!")

    def test_common_words_use_phoneme_dictionary(self):
        self.assertEqual(grapheme_to_phonemes("hello"), ["HH", "EH", "L", "OW"])
        self.assertIn("S", grapheme_to_phonemes("speech"))

    def test_text_to_phonemes_includes_boundaries(self):
        result = text_to_phonemes("Hello Abel")
        self.assertIn("WORD_BOUNDARY", result)

    def test_synthesize_writes_valid_wav(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "speech.wav"
            returned = synthesize("Hello Abel.", path)
            self.assertEqual(returned, path)
            with wave.open(str(path), "rb") as wav_file:
                self.assertEqual(wav_file.getnchannels(), 1)
                self.assertEqual(wav_file.getsampwidth(), 2)
                self.assertGreater(wav_file.getnframes(), 1000)

    def test_empty_text_is_rejected(self):
        with self.assertRaises(ValueError):
            synthesize("@@@", "unused.wav")


if __name__ == "__main__":
    unittest.main()
