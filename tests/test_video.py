"""demo/video.py: scene timing, subtitles and the render script (no ffmpeg or agg needed)."""
import importlib.util
import json
import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("video", REPO / "demo" / "video.py")
video = importlib.util.module_from_spec(spec)
spec.loader.exec_module(video)


class VideoConfigTest(unittest.TestCase):
    def setUp(self):
        self.cfg = video.load()

    def test_length_within_60_to_90_seconds(self):
        self.assertTrue(60 <= video.total_seconds(self.cfg) <= 90)

    def test_every_cast_scene_has_a_recorded_cast(self):
        for s in self.cfg["scenes"]:
            if "cast" in s:
                head = json.loads((REPO / s["cast"]).read_text().splitlines()[0])
                self.assertEqual(head["version"], 2, s["cast"])

    def test_youtube_text_present(self):
        self.assertTrue(self.cfg["youtube"]["title"] and self.cfg["youtube"]["description"])


class SrtTest(unittest.TestCase):
    CFG = {"scenes": [{"seconds": 4, "caption": ["a", "b"]}, {"seconds": 3}, {"seconds": 2, "caption": ["c"]}]}

    def test_cues_split_scene_time_and_skip_silent_scenes(self):
        out = video.srt(self.CFG)
        self.assertEqual(re.findall(r"(\S+) --> (\S+)", out), [
            ("00:00:00,000", "00:00:01,900"), ("00:00:02,000", "00:00:03,900"), ("00:00:07,000", "00:00:08,900")])
        self.assertEqual([c.split("\n")[0] for c in out.split("\n\n")], ["1", "2", "3"])

    def test_stamp_hours(self):
        self.assertEqual(video.stamp(3725.5), "01:02:05,500")


class RenderScriptTest(unittest.TestCase):
    def test_one_segment_per_scene_and_output_in_keluar(self):
        cfg = video.load()
        sh = video.render_script(cfg)
        self.assertEqual(sh.count("seg"), 2 * len(cfg["scenes"]))
        self.assertIn('"$OUT/video.mp4"', sh)
        self.assertIn("subtitles=video.srt", sh)
        self.assertNotIn("CMC_API_KEY=", sh)


if __name__ == "__main__":
    unittest.main()
