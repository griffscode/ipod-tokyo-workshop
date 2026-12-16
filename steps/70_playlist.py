"""Makes a playlist of whole albums you haven't played for a while.

The same albums stay for a week, then it picks again. Uses the play history if you have it.
"""
import random, time
from datetime import date

AUDIO = (".flac", ".mp3", ".m4a", ".ogg", ".opus")


def run(ctx):
    music, cutoff = ctx.ipod / "Music", time.time() - int(ctx.get("rest_days", "30")) * 86400
    recent, plays = set(), ctx.data / "plays.tsv"
    if plays.exists():
        for line in plays.read_text(encoding="utf-8").splitlines():
            row = line.split("\t")
            if len(row) == 5 and row[0].isdigit() and int(row[0]) > cutoff:
                recent.add("/".join(row[4].strip("/").split("/")[1:3]).lower())       # Artist/Album
    albums = {}
    for folder in sorted(music.glob("*/*")):
        key = folder.relative_to(music).as_posix()
        if folder.is_dir() and not folder.name.startswith(".") and key.lower() not in recent:
            songs = sorted(f for f in folder.rglob("*") if f.suffix.lower() in AUDIO and not f.name.startswith("."))
            if songs:
                albums[key] = songs
    if not albums:
        return ctx.say("no albums to choose from yet")
    name = ctx.get("name", "Fresh")
    week = "%d-%d" % date.today().isocalendar()[:2]
    chosen_file = ctx.data / "playlist.txt"
    saved = chosen_file.read_text(encoding="utf-8").splitlines() if chosen_file.exists() else []
    if saved and saved[0] == week and (ctx.ipod / "Playlists" / f"{name}.m3u8").exists():
        return ctx.say(f"keeping this week's {len(saved) - 1} albums")
    picked = random.Random(week).sample(sorted(albums), min(int(ctx.get("albums", "10")), len(albums)))
    ctx.write(f"Playlists/{name}.m3u8", "#EXTM3U\n" + "".join(
        f"/Music/{song.relative_to(music).as_posix()}\n" for key in picked for song in albums[key]))
    if not ctx.dry:
        chosen_file.write_text("\n".join([week, *picked]) + "\n", encoding="utf-8")
    ctx.say(f"{name}: {len(picked)} albums")
