"""Runs the sync against a pretend iPod in a temporary folder. No real iPod needed.

  python -m unittest discover tests
"""
import os, shutil, subprocess, sys, tempfile, unittest
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def snapshot(folder):
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob("*") if p.is_file()}


class SyncTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.app, self.ipod, self.library = (self.tmp / n for n in ("app", "ipod", "library"))
        self.app.mkdir()
        shutil.copy(ROOT / "sync.py", self.app)
        shutil.copytree(ROOT / "steps", self.app / "steps", ignore=shutil.ignore_patterns("__pycache__"))
        (self.ipod / ".rockbox").mkdir(parents=True)
        self.song("Moss Radio/Night Bus/01 Last Stop.mp3", b"one")
        self.song("Moss Radio/Night Bus/02 Wet Coats.mp3", b"two")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def song(self, rel, data):
        path = self.library / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def sync(self, command="run", live="yes", **on):
        on = on or {"music": "keep_free = 0"}
        text = f"[sync]\nipod = {self.ipod}\nlibrary = {self.library}\nlive = {live}\n"
        text += "".join(f"[{name}]\non = yes\n{extra}\n" for name, extra in on.items())
        (self.app / "config.ini").write_text(text, encoding="utf-8")
        result = subprocess.run([sys.executable, str(self.app / "sync.py"), command], capture_output=True, text=True)
        return result.stdout + result.stderr

    def test_preview_changes_nothing(self):
        before = snapshot(self.ipod)
        self.assertIn("2 files to copy", self.sync("preview"))
        self.assertEqual(before, snapshot(self.ipod))

    def test_not_live_means_preview(self):
        before = snapshot(self.ipod)
        self.assertIn("Preview only", self.sync("run", live="no"))
        self.assertEqual(before, snapshot(self.ipod))

    def test_copies_once(self):
        self.assertIn("2 of 2 files copied", self.sync())
        self.assertEqual((self.ipod / "Music/Moss Radio/Night Bus/01 Last Stop.mp3").read_bytes(), b"one")
        self.assertIn("0 of 0 files copied", self.sync())
        self.assertFalse(list(self.ipod.rglob("*.part")))

    def test_edit_with_the_same_size_is_copied_again(self):
        self.sync()
        self.sync()
        path = self.song("Moss Radio/Night Bus/01 Last Stop.mp3", b"ONE")
        os.utime(path, (path.stat().st_mtime + 60,) * 2)
        self.assertIn("1 of 1 files copied", self.sync())
        self.assertEqual((self.ipod / "Music/Moss Radio/Night Bus/01 Last Stop.mp3").read_bytes(), b"ONE")

    def test_never_deletes(self):
        mine = self.ipod / "Music/Only Here/Album/01 Keep Me.mp3"
        mine.parent.mkdir(parents=True)
        mine.write_bytes(b"keep")
        self.sync()
        shutil.rmtree(self.library / "Moss Radio/Night Bus")
        self.sync()
        self.assertTrue(mine.exists())
        self.assertTrue((self.ipod / "Music/Moss Radio/Night Bus/01 Last Stop.mp3").exists())

    def test_stops_before_the_ipod_is_full(self):
        self.assertIn("the iPod is full", self.sync(music="keep_free = 999999999"))
        self.assertFalse((self.ipod / "Music").exists())

    def test_one_broken_step_does_not_stop_the_rest(self):
        (self.app / "steps/05_broken.py").write_text('"""Broken."""\ndef run(ctx):\n    raise ValueError("oops")\n')
        out = self.sync(broken="", music="keep_free = 0")
        self.assertIn("broken: FAILED", out)
        self.assertIn("2 of 2 files copied", out)

    def test_a_step_cannot_write_outside_the_ipod(self):
        (self.app / "steps/05_escape.py").write_text('"""Escape."""\ndef run(ctx):\n    ctx.write("../escaped.txt", "x")\n')
        self.assertIn("escape: FAILED", self.sync(escape=""))
        self.assertFalse((self.tmp / "escaped.txt").exists())

    def test_no_ipod(self):
        shutil.rmtree(self.ipod / ".rockbox")
        self.assertIn("No Rockbox iPod", self.sync())
        self.assertEqual("", self.sync("plugged-in"))

    def test_history_is_not_counted_twice(self):
        (self.ipod / ".rockbox/playback.log").write_text("1797400000:60000:180000:/Music/Moss Radio/Night Bus/01 Last Stop.mp3\n")
        self.assertIn("1 new plays", self.sync(history=""))
        self.assertIn("0 new plays", self.sync(history=""))

    def test_calendar(self):
        start = datetime.now() + timedelta(hours=3)
        (self.tmp / "home.ics").write_text(
            "BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:test\r\nBEGIN:VEVENT\r\nUID:1\r\nDTSTAMP:20260101T000000Z\r\n"
            f"DTSTART:{start:%Y%m%dT%H%M%S}\r\nSUMMARY:Dentist\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n")
        links = self.tmp / "calendars.ini"
        links.write_text(f"[Home]\nlink = {(self.tmp / 'home.ics').as_uri()}\ncolour = sage\n[Gone]\nlink = file:///secret-token\n")
        out = self.sync(calendar=f"links = {links}")
        self.assertIn("1 events from 1 calendar", out)
        self.assertNotIn("Dentist", out)
        self.assertNotIn("secret-token", out)
        card = (self.ipod / ".rockbox/agenda/next.txt").read_text(encoding="utf-8").splitlines()
        self.assertEqual(["Dentist", "sage"], card[1:])
        self.assertIn(f"{start:%H:%M} · Home", card[0])


if __name__ == "__main__":
    unittest.main()
