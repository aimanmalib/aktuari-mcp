"""demo/video.py and demo/show.py agent: scene timing, narration, subtitles, voice mix and the render script
(no ffmpeg, agg or network needed)."""
import contextlib
import importlib.util
import io
import json
import re
import subprocess
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("video", REPO / "demo" / "video.py")
video = importlib.util.module_from_spec(spec)
spec.loader.exec_module(video)
spec = importlib.util.spec_from_file_location("show", REPO / "demo" / "show.py")
show = importlib.util.module_from_spec(spec)
spec.loader.exec_module(show)


class VideoConfigTest(unittest.TestCase):
    def setUp(self):
        self.cfg = video.load()

    def test_length_within_limits(self):
        self.assertTrue(60 <= self.cfg["min_seconds"] <= video.total_seconds(self.cfg) <= self.cfg["max_seconds"] <= 95)

    def test_terminal_text_at_least_28_px(self):
        self.assertGreaterEqual(self.cfg["agg"]["font_size"], 28)

    def test_every_narration_line_used_once_in_order(self):
        used = [lid for s in self.cfg["scenes"] for lid in s.get("lines", [])]
        self.assertEqual(used, list(self.cfg["narration_text"]))

    def test_agent_scene_replays_named_runs(self):
        scene = next(s for s in self.cfg["scenes"] if s["id"] == "agent")
        runs = {arm: json.loads((REPO / path).read_text()) for arm, path in scene["runs"].items()}
        self.assertEqual(runs["without"]["question"], runs["with"]["question"])
        self.assertEqual((show.answer_line(runs["without"]), show.answer_line(runs["with"])), ("8", "63"))
        self.assertEqual(runs["without"]["tool_calls"], [])

    def test_publish_text(self):
        yt = self.cfg["youtube"]
        self.assertEqual((yt["privacy"], yt["made_for_kids"]), ("Unlisted", False))
        self.assertIn("#BuildwithCMC", yt["description"])
        self.assertIn("VIDEO_URL", self.cfg["x_reply"])
        self.assertLessEqual(video.x_length(self.cfg["x_reply"]), 280)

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

    def test_cues_follow_the_voice_when_timed(self):
        cfg = {"voice": {"lead_in": 0.5, "gap": 0.25}, "narration_text": {"a": "x", "b": "y", "c": "z"},
               "scenes": [{"id": "s1", "seconds": 5, "lines": ["a", "b"]}, {"id": "s2", "seconds": 3, "lines": ["c"]}]}
        out = video.srt(cfg, {"a": 2.0, "b": 1.5, "c": 1.0})
        self.assertEqual(re.findall(r"(\S+) --> (\S+)", out), [
            ("00:00:00,500", "00:00:02,500"), ("00:00:02,750", "00:00:04,250"), ("00:00:05,500", "00:00:06,500")])

    def test_voice_longer_than_scene_is_refused(self):
        cfg = {"voice": {"lead_in": 0.5, "gap": 0.25}, "scenes": [{"id": "s1", "seconds": 2, "lines": ["a"]}]}
        with self.assertRaises(ValueError):
            video.voice_plan(cfg, {"a": 1.6})

    def test_long_caption_wraps_to_two_lines(self):
        self.assertEqual(video.wrap("short"), "short")
        self.assertEqual(video.wrap("aaaa bbbb cccc", width=8), "aaaa bbbb\ncccc")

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
        self.assertIn("anullsrc", sh)

    def test_voice_mix_places_lines_and_normalises(self):
        cfg = video.load()
        plan = video.voice_plan(cfg, {lid: 1.0 for lid in cfg["narration_text"]})
        sh = video.render_script(cfg, plan)
        self.assertIn("loudnorm=I=-16:TP=-1.5", sh)
        self.assertIn("adelay=400:all=1", sh)
        self.assertIn("-i voice.wav -map 0:v -map 1:a", sh)
        self.assertNotIn("anullsrc", sh)

    def test_loudness_read_from_ebur128_summary(self):
        err = "frame\n  Summary:\n  Integrated loudness:\n    I:         -16.4 LUFS\n  True peak:\n    Peak:       -3.2 dBFS\n"
        with mock.patch.object(subprocess, "run", return_value=mock.Mock(stderr=err)):
            self.assertEqual(video.loudness("x.mp4"), (-16.4, -3.2))


class AgentSceneTest(unittest.TestCase):
    def test_replay_fits_the_terminal_and_shows_both_answers(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            show.agent(pause=False)
        lines = buf.getvalue().splitlines()
        cfg = video.load()
        self.assertLessEqual(len(lines), cfg["agg"]["rows"])
        self.assertLessEqual(max(map(len, lines)), cfg["agg"]["cols"])
        text = buf.getvalue()
        for want in ("ANSWER: 8", "ANSWER: 63", "same_symbol_count: 63", "20 of 20", " 3 of 20"):
            self.assertIn(want, text)


if __name__ == "__main__":
    unittest.main()
