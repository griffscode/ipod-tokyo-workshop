"""Copies new and changed music to the iPod. Never deletes anything.

A song is copied if the iPod doesn't have it, if its size is different, or if you've edited it
since the last sync. Dates on the iPod can't be trusted, so it keeps its own note of what it copied.
"""
import json, shutil

KINDS = (".flac", ".mp3", ".m4a", ".ogg", ".opus", ".wav", ".aif", ".aiff", ".jpg", ".jpeg", ".png")


def run(ctx):
    if not ctx.library or not ctx.library.is_dir():
        return ctx.say("can't find your music folder. Check `library` in config.ini")
    note = ctx.data / "copied.json"
    copied = json.loads(note.read_text(encoding="utf-8")) if note.exists() else {}
    todo = []
    for src in sorted(ctx.library.rglob("*")):
        rel = src.relative_to(ctx.library)
        if src.suffix.lower() not in KINDS or any(p.startswith(".") for p in rel.parts) or not src.is_file():
            continue
        dst, info = ctx.ipod / "Music" / rel, src.stat()
        key, edited = rel.as_posix(), int(info.st_mtime)
        if not dst.exists() or dst.stat().st_size != info.st_size or copied.get(key, edited) != edited:
            todo.append((src, rel, info.st_size, edited))
        else:
            copied[key] = edited
    size = sum(t[2] for t in todo)
    if ctx.dry:
        return ctx.say(f"{len(todo)} files to copy ({size / 1e9:.1f} GB)")
    spare = float(ctx.get("keep_free", "2")) * 1e9
    done, failed, full = 0, 0, False
    try:
        for src, rel, bytes_, edited in todo:
            if shutil.disk_usage(ctx.ipod).free - bytes_ < spare:
                full = True
                break
            try:
                ctx.put(src, f"Music/{rel.as_posix()}")
                copied[rel.as_posix()] = edited
                done += 1
            except OSError as e:
                failed += 1
                ctx.say(f"couldn't copy {rel} ({e.strerror})")
                if not (ctx.ipod / ".rockbox").is_dir():
                    ctx.say("the iPod has gone. Plug it back in and it carries on from here.")
                    break
    finally:
        note.write_text(json.dumps(copied, ensure_ascii=False), encoding="utf-8")
    ctx.say(f"{done} of {len(todo)} files copied" + (f", {failed} failed" if failed else "") + (", and the iPod is full" if full else ""))
