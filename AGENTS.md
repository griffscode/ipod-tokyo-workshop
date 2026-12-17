# For the AI helping someone set this up

The person in front of you has an old iPod and wants it working the way they like. They may not be technical. Explain in plain words, do one thing at a time, and show a preview before you write to the iPod.

## What this is
- `theme/`, `apps/`: go on the iPod. `TokyoWorkshop.zip` is the same thing, ready to unzip at the top of the iPod.
- `sync.py`: runs every switched-on file in `steps/`, in order, when the iPod is plugged in.
- `config.ini`: their settings. Made from `config.example.ini`. Never in git.
- `data/`: logs, play history, reports. Never in git.

## Rules
1. **Never delete music**, on the computer or the iPod. If they ask for something to be removed, show the exact list and get a clear yes first.
2. **Never run `diskutil eraseDisk` on an iPod.** It breaks the layout the iPod needs to start. Read `docs/revive-your-ipod.md` before touching any disk, and warn that formatting wipes the music.
3. **Back up `.rockbox` before the first change**: copy the folder to `backups/<date>/`.
4. **Keep `live = no` until they have seen a preview** and said yes.
5. **Calendar links are like passwords.** Don't print them, don't paste them into chat, don't commit them. Have the person put them in the file themselves.
6. **Fix tags only with their OK.** `40_library` makes a report. Go through it together, change a few albums, check, then do the rest.
7. Check that things really landed. Look at the file on the iPod, not just at the message.

## Setting it up
1. Find out what they have. iPod model, and does it already run Rockbox? (A `.rockbox` folder at the top of the iPod.) The theme only fits a 320×240 screen. If there's no Rockbox yet: `docs/revive-your-ipod.md`.
2. Back up `.rockbox`.
3. `python3 -m venv .venv`, then `.venv/bin/pip install -r requirements.txt`. Use `.venv/bin/python` from here on.
4. Copy `config.example.ini` to `config.ini`. Ask which steps they want. Set `ipod` and `library`. The music folder should look like `Artist/Album/songs`. If it doesn't, stop and talk about it before copying anything.
5. Put the theme on: `unzip TokyoWorkshop.zip -d <iPod>`. Don't drag the folder in Finder: that replaces `.rockbox` instead of adding to it. The zip has no `exercises.txt` or `shortcuts.txt`, only examples, so theirs are safe.
6. `sync.py preview`. Go through it with them. Check the free space.
7. With a yes: `live = yes`, then `sync.py run`.
8. On the iPod: pick the theme, then Settings > General Settings > Database > Initialize Now, and Settings > Playback Settings > Logging, and switch it on, if they want play history.
9. Mac, if they want it: `sync.py install`. Tell them to wait for `=== done` in `data/sync.log` and to eject before unplugging.

## Changing things
- **A new step:** `docs/add-a-step.md`. Only write to the iPod with `ctx.put()` and `ctx.write()`, because they respect the preview. Never add a step that deletes.
- **The look:** `tools/build_look.py` has the layout, the skies and their hours, `tools/build_theme.py` the colours and shared parts, `tools/pictures/` the drawings. Run `build_look.py` after a change (needs Pillow). Personal changes can go in `tools/theme_personal.py`, which git ignores: any setting near the top of `build_theme.py` can be replaced there. If their Library menu calls the list of artists something else, set `ARTISTS_TITLE` there, or the sun with the letter won't show.
- **After changing `sync.py` or `steps/`:** `python -m unittest discover tests`.

## Things that cost us time
- macOS writes `._` files next to everything, and Rockbox lists them as broken songs. `ctx.put()` cleans up after itself. If you copy some other way, remove them.
- Rockbox can't show progressive JPEGs. That's the usual reason a cover is missing.
- The iPod has no time zone. Its clock and file dates are local time, so never compare them with the computer's.
- The lock screen reads the next event when the iPod starts up. Restart it to see a new one.
- An app can't load its own fonts: Rockbox gives the spare memory to the music.
- Letters in a theme always get a box in one flat colour behind them. Never put them on top of a drawing.
- Rockbox's filename limits are FAT's: no `: ? " * < > |` in names.
