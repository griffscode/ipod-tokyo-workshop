# Bring an iPod Classic back

This is what I learned getting one 120 GB Classic working again with a Mac. It's one iPod, so treat it as notes from a friend. Rockbox's [own manual](https://www.rockbox.org/manual.shtml) is the real thing.

**A strange screen usually isn't a dead iPod.** Mine looked finished more than once. Every time, it was a message saying what it needed.

**Formatting wipes the music.** Make sure you have it somewhere else first.

## Which iPod is it?

These notes are for the **iPod Classic** (80, 120 and 160 GB, from 2007 on). Rockbox calls it `ipod6g`. Older iPods run Rockbox too, but they're installed in another way, so follow the manual for those.

## What does it do when you restart it?

Hold Menu and the middle button until it restarts.

| You see | What it means | What to do |
|---|---|---|
| Nothing | Probably flat | Charge it for an hour, then try again |
| Apple's normal menu | No Rockbox yet | [Install it](#putting-rockbox-on) |
| Rockbox's start-up screen, stuck | It can't find its files | [Set up the disk again](#setting-up-the-disk-again) |
| "No partition found", then "Plug USB cable" | It can't read the disk | Plug it in. This screen is the way in: [set up the disk again](#setting-up-the-disk-again) |
| Rockbox | It works | Go and put some music on it |

## Putting Rockbox on

Follow [Rockbox's manual for the iPod Classic](https://www.rockbox.org/manual.shtml). There are two parts: a small starter that goes inside the iPod, and the `.rockbox` folder that goes on its disk.

Two things that may save you an evening:

- `ipodpatcher`, which a lot of old guides mention, doesn't work on the Classic.
- Rockbox needs the disk in the Windows format (FAT32). If yours was set up on a Mac, do the next part too.

## Setting up the disk again

This wipes the music, and fixes most things.

1. Plug the iPod in and run `diskutil list`. Find the iPod by its size. **Check twice.** The wrong one here is your computer's own disk, or a backup.
2. Look for the big part of the iPod, with a name like `disk4s2`. If you also see a small one of about 200 MB, that's Apple's own software. Leave it alone.
3. Format **only the big part**, using your own number:

   ```
   diskutil eraseVolume FAT32 IPOD disk4s2
   ```

4. Download the latest [Rockbox for the Classic](https://download.rockbox.org/daily/ipod6g/rockbox-ipod6g.zip), then:

   ```
   unzip rockbox-ipod6g.zip -d /Volumes/IPOD
   diskutil eject /Volumes/IPOD
   ```

5. Restart it with Menu and the middle button.

### The mistake that cost me a day

**Never use `eraseDisk` on it.** It sounds right and it looks like it worked, but it writes a new layout inside the old one, and the iPod can't find anything afterwards. It's `eraseVolume`, on the big part only.

If you've already done it, you haven't broken it. You'll get "No partition found". Plug it in on that screen, and start again from step 1.

## Apple's software is still there

Restart it, and slide the Hold switch on the moment the screen lights up. The window is short. It's the quickest way to check that the iPod itself is fine.

## Then

[Put the theme on](setup.md).
