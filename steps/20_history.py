"""Saves what you've played to data/plays.tsv. Needs Playback Settings > Logging on the iPod.

Columns: time, readable time, milliseconds played, song length, path on the iPod.
Reading the same log twice is harmless.
"""
from datetime import datetime, timezone


def run(ctx):
    logs = sorted((ctx.ipod / ".rockbox").glob("playback*.log"))
    if not logs:
        return ctx.say("no play log on the iPod yet. Is logging switched on?")
    out = ctx.data / "plays.tsv"
    seen = set()
    if out.exists():
        for line in out.read_text(encoding="utf-8").splitlines():
            row = line.split("\t")
            if len(row) == 5:
                seen.add((row[0], row[4]))
    new = []
    for log in logs:
        for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
            row = line.split(":", 3)              # time:played:length:/path
            if len(row) != 4 or not row[0].isdigit() or (row[0], row[3]) in seen:
                continue
            seen.add((row[0], row[3]))
            # The iPod has no time zone: its local time is stored as if it were UTC.
            when = datetime.fromtimestamp(int(row[0]), tz=timezone.utc)
            new.append("\t".join([row[0], f"{when:%Y-%m-%d %H:%M}", *row[1:]]) + "\n")
    if not ctx.dry:
        with open(out, "a", encoding="utf-8") as f:
            f.writelines(new)
    ctx.say(f"{len(new)} new plays")
