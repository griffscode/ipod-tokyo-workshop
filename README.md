# iPod, Tokyo Workshop

**An old iPod that knows what's next in my day.**

![Six screens: the main menu with a sunrise behind Mount Fuji, the main menu with someone in a beanie listening to an iPod, now playing with a train crossing a river, and the lock screen in the morning, at dusk and at night](docs/images/screens.png)

It's an iPod Classic with my music on it and no notifications. It runs [Rockbox](https://www.rockbox.org), free software made by people who never gave up on old music players.

This is what I built on top: a theme, two small apps, and a helper that gets everything ready when you plug the iPod in. I made it with an AI, and you can set it up with yours.

## What it does

- **The lock screen shows what's next** in your calendar, by a river that goes from dawn to night with your day.
- **Your song is a train.** It crosses the river while the music plays.
- **The main menu has a view.** Scroll down and the sun goes with you.
- **It logs your runs and gym sessions.**
- **New music copies itself over** when you plug in.
- **Covers show up straight away**, at the right size.
- **You get a playlist of albums** you haven't played for a while.
- **It finds the mess in your library** and tells you about it. Fixing it is up to you.

It never deletes music, from the iPod or from your computer. Nothing goes to a server of mine, because I don't have one.

## Just want the theme?

You need an iPod Classic with Rockbox on it. If yours is in a drawer, start with [bringing it back](docs/revive-your-ipod.md).

1. Download [TokyoWorkshop.zip](TokyoWorkshop.zip).
2. Unzip it onto the iPod, so its `.rockbox` folder joins the one already there. On a Mac do it from Terminal, because Finder replaces folders instead of joining them:
   `unzip TokyoWorkshop.zip -d /Volumes/IPOD`
3. On the iPod: Settings > Theme Settings > Browse Theme Files > TokyoWorkshop.

The two apps are in Plugins > Applications: `agenda` and `training_log`. [More on setting up](docs/setup.md), including shortcuts to them and the short main menu.

## Want the rest?

Download this project, open the folder with your AI (Claude Code, Codex, or whatever you use), and say:

> Read AGENTS.md and help me set up my iPod.

It'll ask where your music lives, what you want switched on, and show you a preview before anything gets written.

Rather do it by hand? [It's four steps](docs/setup.md).

## The plug-in helper

Plug the iPod in, and it runs whatever is in the `steps` folder, in order:

| Step | What it does |
|---|---|
| `10_calendar` | Your next event on the lock screen, two weeks in the Agenda app |
| `20_history` | Saves what you've played |
| `30_training` | Saves your training log |
| `40_library` | Lists anything odd in your music folder. Changes nothing |
| `50_music` | Copies new and changed music |
| `60_covers` | Makes covers the theme can show |
| `70_playlist` | Picks whole albums you haven't played lately |

Switch off the ones you don't want. [Add your own](docs/add-a-step.md): a step is one small file.

Mine does a few more things that only make sense for me. That's the idea. Take the frame and make it yours.

## Good to know

- Made on one iPod Classic (120 GB) and one Mac. The theme is drawn for the Classic's 320×240 screen.
- The helper starts by itself on a Mac only. On Linux and Windows you can run it by hand, but I haven't tried it there.
- The pictures above are from the Rockbox simulator, with bands I made up.
- The drawings take about 1.4 MB of the iPod's 64 MB of memory.

## What's here

| Folder or file | What it's for |
|---|---|
| `TokyoWorkshop.zip` | The theme and apps, ready to unzip onto the iPod |
| `AGENTS.md` | What your AI needs to know |
| `sync.py`, `steps/` | The plug-in helper |
| `theme/`, `apps/` | What's inside the zip |
| `eq/` | Sound settings for a few headphones |
| `tools/` | Change the colours, the layout or the drawings, and build the theme again |
| `docs/` | Setup, adding a step, bringing an iPod back |
| `tests/` | Checks the helper on a pretend iPod |

## Credit where it's due

None of this exists without [Rockbox](https://www.rockbox.org) and the people behind it. The bootloader for the Classic comes from the freemyipod crew. The letters are Dela Gothic One and IBM Plex Sans. The sound settings lean on [AutoEq](https://github.com/jaakkopasanen/AutoEq), oratory1990, RTINGS and Earphones Archive. [The full list](THIRD-PARTY.md).

It shares its colours with [my phone](https://github.com/griffscode/sidephone-tokyo-workshop).

## Licence

[MIT](LICENSE) for my part. Use it, change it, pass it on. The fonts have [their own](OFL.txt).

Not connected to Apple or Rockbox.
