"""Makes album covers the exact size the theme needs, so they show up straight away.

Uses the picture in the album folder (cover.jpg, folder.jpg...) or the one inside the songs.
Writes cover.132x132.jpg next to the album on the iPod. Rockbox can't open progressive JPEGs,
which is why some covers never appear: these are always the plain kind.
"""
import io, re

SIZE = 132
AUDIO = (".flac", ".mp3", ".m4a", ".ogg", ".opus")
NOT_FRONT = {"back", "cd", "disc", "inlay", "inside", "booklet", "tray", "artist"}


def picture_file(folder):
    files = [f for f in folder.iterdir() if f.suffix.lower() in (".jpg", ".jpeg", ".png") and not f.name.startswith(".")
             and not re.match(r"cover\.\d+x\d+\.", f.name.lower()) and not NOT_FRONT & set(re.split(r"[^a-z]+", f.stem.lower()))]
    files.sort(key=lambda f: (not f.name.lower().startswith(("cover", "folder", "front")), -f.stat().st_size))
    return files[0] if files else None


def picture_inside(song):
    import mutagen
    music = mutagen.File(song)
    if music is None:
        return None
    pictures = list(getattr(music, "pictures", None) or [])
    for key, value in (music.tags or {}).items():
        if key.startswith("APIC"):
            pictures.append(value)
        elif key == "covr" and value:
            return bytes(value[0])
    pictures.sort(key=lambda p: getattr(p, "type", 0) != 3)      # 3 = front cover
    return pictures[0].data if pictures else None


def small(source):
    from PIL import Image
    image = Image.open(source).convert("RGB")
    side = min(image.size)
    left, top = (image.width - side) // 2, (image.height - side) // 2
    out = io.BytesIO()
    image.crop((left, top, left + side, top + side)).resize((SIZE, SIZE), Image.LANCZOS).save(
        out, "JPEG", quality=92, progressive=False, subsampling=0)
    return out.getvalue()


def run(ctx):
    if not ctx.library or not ctx.library.is_dir():
        return ctx.say("can't find your music folder. Check `library` in config.ini")
    made, missing = 0, []
    for folder in sorted(ctx.library.glob("*/*")):
        rel = folder.relative_to(ctx.library)
        if not folder.is_dir() or folder.name.startswith(".") or not (ctx.ipod / "Music" / rel).is_dir():
            continue
        songs = sorted(f for f in folder.iterdir() if f.suffix.lower() in AUDIO and not f.name.startswith("."))
        if not songs:
            continue
        picture = picture_file(folder)
        source = picture or songs[0]
        there = ctx.ipod / "Music" / rel / f"cover.{SIZE}x{SIZE}.jpg"
        if there.exists() and there.stat().st_mtime >= source.stat().st_mtime:
            continue
        try:
            inside = None if picture else picture_inside(songs[0])
            if not picture and not inside:
                missing.append(rel.as_posix())
                continue
            ctx.write(f"Music/{rel.as_posix()}/{there.name}", small(picture or io.BytesIO(inside)))
            made += 1
        except Exception as e:
            missing.append(f"{rel.as_posix()} (couldn't read the picture: {type(e).__name__})")
    (ctx.data / "missing-covers.txt").write_text("".join(f"- {m}\n" for m in missing) or "None missing.\n", encoding="utf-8")
    ctx.say(f"{made} {'to make' if ctx.dry else 'made'}, {len(missing)} albums without one" + (" (data/missing-covers.txt)" if missing else ""))
