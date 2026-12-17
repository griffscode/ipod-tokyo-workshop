# Setting it up by hand

You need Python 3.10 or newer, and an iPod Classic that already runs Rockbox. If it doesn't yet: [bring it back first](revive-your-ipod.md).

**First, copy the `.rockbox` folder from your iPod to somewhere safe.** If you don't like what happens, you put it back. It's hidden: on a Mac, press Cmd+Shift+. in Finder to see it.

## 1. The theme and the apps

```
unzip TokyoWorkshop.zip -d /Volumes/IPOD
```

On the iPod: Settings > Theme Settings > Browse Theme Files > TokyoWorkshop.

**The short main menu.** The drawings belong to five lines: Library, Playlists, Now playing, Shortcuts and Settings. To get just those: Settings > Manage Settings > Browse .cfg Files > `Short main menu`. With the normal menu everything works too, but most lines show the same sunrise.

The apps are in Plugins > Applications. To get them in the Shortcuts menu, copy [`apps/shortcuts.example.txt`](../apps/shortcuts.example.txt) to `.rockbox/shortcuts.txt` on the iPod. Already have shortcuts? Add these to the end of yours.

For your own gym exercises, save `Training/exercises.example.txt` as `exercises.txt` in the same folder on the iPod and change the list.

## 2. The helper

```
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp config.example.ini config.ini
```

Open `config.ini`. Say where your music is, and switch on the steps you want. Your music should be in folders like `Artist/Album/songs`.

## 3. Look before you leap

```
.venv/bin/python sync.py preview
```

Nothing is written. Happy with it? Change `live = no` to `live = yes` in `config.ini`, and then:

```
.venv/bin/python sync.py run
```

The first time takes a while. Afterwards, on the iPod: Settings > General Settings > Database > Initialize Now.

## 4. Let it run by itself (Mac)

```
.venv/bin/python sync.py install
```

Now it runs whenever you plug the iPod in. Wait for `=== done` in `data/sync.log`, then eject. `sync.py uninstall` stops it. If you move this folder, install it again.

The Mac may ask if Python can use a removable disk. Say yes, or it can't see the iPod.

## Your calendar

Most calendars can give you a private link ending in `.ics`. Look for "secret address" or "share with a link". **Anyone with that link can read your calendar**, so keep it to yourself.

```
mkdir -p ~/.config/tokyo-workshop-ipod
cp calendars.example.ini ~/.config/tokyo-workshop-ipod/calendars.ini
```

Put your links in that file, then switch on `[calendar]` in `config.ini`. It lives outside this folder so you can't share it by accident.

The lock screen picks up the next event when the iPod starts.

## Play history

On the iPod: Settings > Playback Settings > Logging, and switch it on. The playlist step uses it to leave out what you've just heard.

## Sound

Copy the presets you want from `eq/` to `.rockbox/eqs/` on the iPod. Then Settings > Sound Settings > Equalizer > Browse EQ Presets.

## Going back

Pick another theme on the iPod, or put your copy of `.rockbox` back.
