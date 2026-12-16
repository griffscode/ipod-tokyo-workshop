"""Looks through your music for mess and writes a list to data/library-report.txt. Changes nothing.

This is the part where an AI is useful: give it the report, go through the list together,
and only then let it fix tags or folders.
"""
import re
from collections import Counter, defaultdict

AUDIO = (".flac", ".mp3", ".m4a", ".ogg", ".opus")


def tag(song, key):
    return str((song.get(key) or [""])[0]).strip() if song is not None else ""


def plain(name):
    return re.sub(r"[^\w]", "", re.sub(r"\s*[\(\[].*$", "", name.lower()))


def check_album(where, songs, opener):
    tags = []
    for path in songs:
        try:
            song = opener(path)
        except Exception:
            song = None
        if song is None:
            yield f"can't read: {where}/{path.name}"
        else:
            tags.append({k: tag(song, k) for k in ("album", "albumartist", "tracknumber", "discnumber")})
    albums = {t["album"] for t in tags if t["album"]}
    if len(albums) > 1:
        yield f"more than one album in a folder: {where} ({', '.join(sorted(albums))})"
    if any(not t["album"] for t in tags):
        yield f"songs with no album name: {where}"
    if any(not t["albumartist"] for t in tags):
        yield f"songs with no album artist: {where}"
    number = lambda v: v.split("/")[0].lstrip("0")
    places = Counter((number(t["discnumber"]) or "1", number(t["tracknumber"])) for t in tags)
    if any(not track for _, track in places):
        yield f"songs with no track number: {where}"
    if any(n > 1 and track for (_, track), n in places.items()):
        yield f"two songs with the same track number: {where}"


def run(ctx):
    import mutagen
    if not ctx.library or not ctx.library.is_dir():
        return ctx.say("can't find your music folder. Check `library` in config.ini")
    found, count = [], 0
    artists = [a for a in sorted(ctx.library.iterdir()) if a.is_dir() and not a.name.startswith(".")]
    names = {a.name.lower(): a.name for a in artists}
    for artist in artists:
        main = re.split(r"\s+(?:&|and|with|feat\.?|ft\.?|vs\.?)\s+|,\s+|_", artist.name, maxsplit=1, flags=re.I)[0].lower()
        if main != artist.name.lower() and main in names:
            found.append(f"might belong under {names[main]}: {artist.name}")
        same = defaultdict(list)
        for entry in sorted(artist.iterdir()):
            if entry.name.startswith("."):
                continue
            if entry.is_file() and entry.suffix.lower() in AUDIO:
                found.append(f"song outside an album folder: {artist.name}/{entry.name}")
            if not entry.is_dir():
                continue
            songs = sorted(f for f in entry.rglob("*") if f.suffix.lower() in AUDIO and not f.name.startswith("."))
            if songs:
                count += 1
                same[plain(entry.name)].append(entry.name)
                found += check_album(f"{artist.name}/{entry.name}", songs, lambda p: mutagen.File(p, easy=True))
        found += [f"same album twice? {artist.name}: {' / '.join(v)}" for k, v in same.items() if k and len(v) > 1]
    (ctx.data / "library-report.txt").write_text("".join(f"- {f}\n" for f in found) or "Nothing to fix.\n", encoding="utf-8")
    ctx.say(f"{count} albums checked, {len(found)} things to look at" + (" (data/library-report.txt)" if found else ""))
