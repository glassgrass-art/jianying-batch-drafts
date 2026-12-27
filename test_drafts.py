import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from drafts import batch, captions, jy, pairs


class Tests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.source = Path(temp.name) / "input"
        self.out = Path(temp.name) / "drafts"
        self.source.mkdir()
        self.out.mkdir()

    def sample(self, name="样片 01", dims="320x180"):
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                        f"testsrc2=size={dims}:rate=30:duration=3", "-c:v", "libx264",
                        str(self.source / f"{name}.mp4")], check=True)
        (self.source / f"{name}.srt").write_text(
            "1\n00:00:00,100 --> 00:00:01,000\n你好\nHello\n\n"
            "2\n00:00:01,000 --> 00:00:03,000\nEnd\n", encoding="utf-8-sig")

    def test_batch(self):
        self.sample()
        self.sample("portrait", "180x320")
        self.assertEqual(len(batch(self.source, self.out, check=True)), 2)
        self.assertFalse(list(self.out.iterdir()))
        batch(self.source, self.out, 10, -0.55)
        ids = set()
        for dest in self.out.iterdir():
            jy.DraftFolder(str(self.out)).load_template(dest.name)
            data = json.loads((dest / "draft_content.json").read_text(encoding="utf-8"))
            meta = json.loads((dest / "draft_meta_info.json").read_text(encoding="utf-8"))
            ids.add(data["id"])
            self.assertEqual(meta["draft_id"], data["id"])
            self.assertEqual(Path(meta["draft_fold_path"]).resolve(), dest.resolve())
            self.assertEqual(data["canvas_config"]["width"], 180 if "portrait" in dest.name else 320)
            self.assertEqual(data["duration"], 3000000)
            self.assertEqual([t["type"] for t in data["tracks"]], ["video", "text"])
            self.assertTrue(Path(data["materials"]["videos"][0]["path"]).is_file())
            segs = data["tracks"][1]["segments"]
            self.assertEqual(len(segs), 2)
            self.assertEqual(segs[0]["target_timerange"], {"start":100000, "duration":900000})
            self.assertEqual(segs[0]["clip"]["transform"]["y"], -0.55)
            text = json.loads(data["materials"]["texts"][0]["content"])
            self.assertEqual(text["text"], "你好\nHello")
            self.assertEqual(text["styles"][0]["size"], 10)
        self.assertEqual(len(ids), 2)

    def test_existing(self):
        self.sample()
        dest = self.out / "JY-样片 01"
        dest.mkdir()
        with self.assertRaises(FileExistsError):
            batch(self.source, self.out)
        self.assertFalse(list(dest.iterdir()))

    def test_ambiguous(self):
        for name in ["clip.mp4", "clip.mov", "clip.srt"]:
            (self.source / name).touch()
        with self.assertRaises(ValueError):
            list(pairs(self.source))

    def test_missing(self):
        (self.source / "orphan.srt").touch()
        with self.assertRaises(ValueError):
            batch(self.source, self.out)

    def test_bad_subtitle_stops_batch(self):
        self.sample("a")
        self.sample("b")
        (self.source / "b.srt").write_bytes(b"invalid")
        with self.assertRaises(ValueError):
            batch(self.source, self.out)
        self.assertFalse(list(self.out.iterdir()))

    def test_staging_cleanup(self):
        self.sample()
        with patch("drafts.create", side_effect=RuntimeError("fail")):
            with self.assertRaises(RuntimeError):
                batch(self.source, self.out)
        self.assertFalse(list(self.out.iterdir()))

    def test_invalid_ranges(self):
        for raw in ["", "00:00:01,000 --> 00:00:00,000\nHi",
                    "00:00:00,000 --> 00:00:05,000\nHi",
                    "00:00:00,000 --> 00:00:01,000\nA\n\n00:00:00,500 --> 00:00:02,000\nB"]:
            with self.assertRaises(ValueError):
                captions(raw, 3000000)


if __name__ == "__main__":
    unittest.main()
