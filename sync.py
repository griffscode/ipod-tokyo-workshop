#!/usr/bin/env python3
"""Plug in the iPod, and this runs everything in steps/, in order.

  python sync.py preview        show what would happen, change nothing
  python sync.py run            do it (only once `live = yes` in config.ini)
  python sync.py steps          list the steps and whether they're on
  python sync.py install        Mac: run by itself whenever the iPod is plugged in
  python sync.py uninstall      stop doing that

A step is a file in steps/ with a `run(ctx)` function. See docs/add-a-step.md.

What every step can rely on:
  - It only runs when a Rockbox iPod is really there.
  - Two runs never overlap. One broken step doesn't stop the others.
  - ctx.put() and ctx.write() only write inside the iPod, and do nothing in a preview.
  - There is no delete. Nothing here removes music from the iPod or the computer.
"""
import configparser, importlib.util, os, plistlib, shutil, subprocess, sys, time, traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"                      # logs, play history, what was copied. Not in git.
LABEL = "tokyo-workshop.ipod-sync"
AGENT = Path.home() / "Library/LaunchAgents" / f"{LABEL}.plist"


class Context:
    """What a step gets to work with."""
    def __init__(self, cfg, name, dry):
        self.cfg, self.name, self.dry, self.data = cfg, name, dry, DATA
        self.ipod = Path(cfg.get("sync", "ipod")).expanduser()
        lib = cfg.get("sync", "library", fallback="").strip()
        self.library = Path(lib).expanduser() if lib else None

    def get(self, key, default=""):
        """A setting from this step's own section in config.ini."""
        return self.cfg.get(self.name, key, fallback=default).strip()

    def say(self, text):
        print(f"{self.name}: {text}", flush=True)

    def _target(self, rel):
        path = (self.ipod / rel).resolve()
        if not path.is_relative_to(self.ipod.resolve()):
            raise ValueError(f"{rel} is outside the iPod")
        return path

    def _finish(self, tmp, dst):
        os.replace(tmp, dst)
        for junk in (dst.with_name("._" + dst.name), tmp.with_name("._" + tmp.name)):
            junk.unlink(missing_ok=True)       # Mac leftovers that Rockbox would list as songs

    def put(self, src, rel):
        """Copy a file to the iPod. The old copy stays until the new one is complete."""
        dst = self._target(rel)
        if self.dry:
            return
        dst.parent.mkdir(parents=True, exist_ok=True)
        tmp = dst.with_name(dst.name + ".part")
        try:
            shutil.copyfile(src, tmp)          # contents only: FAT can't hold Mac attributes
            self._finish(tmp, dst)
        except OSError:
            tmp.unlink(missing_ok=True)
            raise

    def write(self, rel, content):
        """Write text or bytes to a file on the iPod."""
        dst = self._target(rel)
        if self.dry:
            return
        dst.parent.mkdir(parents=True, exist_ok=True)
        tmp = dst.with_name(dst.name + ".part")
        tmp.write_bytes(content.encode("utf-8") if isinstance(content, str) else content)
        self._finish(tmp, dst)


def load_config():
    cfg = configparser.ConfigParser(interpolation=None)
    cfg.read_dict({"sync": {"ipod": "/Volumes/IPOD", "library": "", "live": "no"}})
    path = HERE / "config.ini"
    if not path.exists():
        sys.exit("No config.ini yet. Copy config.example.ini to config.ini and fill it in.")
    cfg.read(path, encoding="utf-8")
    return cfg


def steps(cfg):
    for path in sorted((HERE / "steps").glob("[0-9]*_*.py")):
        name = path.stem.split("_", 1)[1]
        yield name, path, cfg.getboolean(name, "on", fallback=False)


def run_steps(cfg, dry):
    failed = 0
    for name, path, on in steps(cfg):
        if not on:
            continue
        try:
            spec = importlib.util.spec_from_file_location(name, path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            module.run(Context(cfg, name, dry))
        except Exception as e:                  # one broken step must not stop the rest
            failed += 1
            print(f"{name}: FAILED: {type(e).__name__} (details in data/errors.log)", flush=True)
            with open(DATA / "errors.log", "a", encoding="utf-8") as f:
                f.write(f"=== {time.strftime('%Y-%m-%d %H:%M')} {name}\n{traceback.format_exc()}\n")
    return failed


def take_lock():
    lock = DATA / ".lock"
    try:
        lock.mkdir()
    except FileExistsError:
        if time.time() - lock.stat().st_mtime < 2 * 3600:
            return None
        lock.touch()                            # left behind by a crash or a restart
    return lock


def run(dry, plugged_in=False):
    cfg = load_config()
    DATA.mkdir(exist_ok=True)
    ipod = Path(cfg.get("sync", "ipod")).expanduser()
    if not (ipod / ".rockbox").is_dir():
        # The Mac calls this for every disk that's plugged in, so say nothing when it isn't the iPod.
        return 0 if plugged_in else sys.exit(f"No Rockbox iPod at {ipod}. Is it plugged in, and is the name right in config.ini?")
    if not dry and not cfg.getboolean("sync", "live"):
        print("Preview only: `live` is off in config.ini.")
        dry = True
    lock = take_lock()
    if not lock:
        return 0 if plugged_in else sys.exit("Another sync is still running.")
    try:
        stamp = DATA / ".last-run"
        if plugged_in:
            if stamp.exists() and time.time() - stamp.stat().st_mtime < 600:
                return 0
            time.sleep(3)                       # let the disk settle
        stamp.touch()
        print(f"=== {time.strftime('%Y-%m-%d %H:%M')} {'preview' if dry else 'sync'}", flush=True)
        failed = run_steps(cfg, dry)
        print(f"=== done{f', {failed} step(s) failed' if failed else ''}", flush=True)
        return 1 if failed else 0
    finally:
        lock.rmdir()


def install():
    if sys.platform != "darwin":
        sys.exit("Running by itself is only built for the Mac so far. Anywhere else, use: python sync.py run")
    DATA.mkdir(exist_ok=True)
    AGENT.parent.mkdir(parents=True, exist_ok=True)
    log = str(DATA / "sync.log")
    AGENT.write_bytes(plistlib.dumps({"Label": LABEL, "StartOnMount": True, "StandardOutPath": log, "StandardErrorPath": log,
                                      "ProgramArguments": [sys.executable, str(HERE / "sync.py"), "plugged-in"]}))
    domain = f"gui/{os.getuid()}"
    subprocess.run(["launchctl", "bootout", f"{domain}/{LABEL}"], capture_output=True)
    subprocess.run(["launchctl", "bootstrap", domain, str(AGENT)], check=True)
    print(f"Done. It runs when you plug the iPod in. Wait for '=== done' in {log} before you unplug it.")


def uninstall():
    subprocess.run(["launchctl", "bootout", f"gui/{os.getuid()}/{LABEL}"], capture_output=True)
    AGENT.unlink(missing_ok=True)
    print("Done. It won't run by itself any more.")


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "preview":
        sys.exit(run(dry=True))
    if cmd == "run":
        sys.exit(run(dry=False))
    if cmd == "plugged-in":
        sys.exit(run(dry=False, plugged_in=True))
    if cmd == "steps":
        for name, path, on in steps(load_config()):
            print(f"{'on ' if on else 'off'}  {name:<10} {(path.read_text(encoding='utf-8').split(chr(34) * 3)[1].splitlines() or [''])[0]}")
    elif cmd == "install":
        install()
    elif cmd == "uninstall":
        uninstall()
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
