import os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from render_cues import parse_srt, script_runs, wrap_text

class FakeDraw:
    def textlength(self, text, font=None):
        return len(text) * 10

class RenderCuesTests(unittest.TestCase):
    def test_parse_preserves_explicit_lines(self):
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", delete=False) as f:
            f.write("1\n00:00:01,000 --> 00:00:03,000\nပထမစာကြောင်း\nsecond line\n")
            path = f.name
        try:
            self.assertEqual(parse_srt(path), ["ပထမစာကြောင်း\nsecond line"])
        finally:
            os.unlink(path)

    def test_wrap_words_to_max_width(self):
        lines = wrap_text(FakeDraw(), "one two three four", 70, None, None)
        self.assertEqual(lines, ["one two", "three", "four"])
        self.assertTrue(all(len(line) * 10 <= 70 for line in lines))

    def test_wrap_splits_word_wider_than_frame(self):
        lines = wrap_text(FakeDraw(), "abcdefghij", 40, None, None)
        self.assertEqual(lines, ["abcd", "efgh", "ij"])

    def test_script_runs_split_myanmar_and_latin(self):
        runs = script_runs("မြန်မာ Andromeda")
        self.assertTrue(any(is_my for is_my, _ in runs))
        self.assertTrue(any(not is_my and "Andromeda" in run for is_my, run in runs))


class SampleSrtTests(unittest.TestCase):
    def test_bundled_sample_parses(self):
        path = os.path.join(os.path.dirname(__file__), "..", "examples", "sample.srt")
        cues = parse_srt(path)
        self.assertEqual(len(cues), 3)
        self.assertIn("Andromeda", cues[1])

if __name__ == "__main__":
    unittest.main()
