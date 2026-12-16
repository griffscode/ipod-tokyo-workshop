#!/usr/bin/env python3
"""Build the Tokyo Workshop Rockbox theme (ipod6g, 320x240) into theme/.rockbox/.

Writes: themes/TokyoWorkshop.cfg, wps/TokyoWorkshop.{sbs,wps},
        wps/TokyoWorkshop/*.bmp.
Fonts are ready-made, in theme/.rockbox/fonts/.
Validate with:  cd theme && ../tools/bin/checkwps.ipod6g .rockbox/wps/TokyoWorkshop.sbs

Rendering facts this layout relies on (checked in Rockbox source @ 8cfa4bfd8c):
- Every text line first fills its rect with the viewport background (%Vb), so
  text viewports must sit on a flat colour and set %Vb to match it.
- %Vb/%Vf may sit inside a conditional (fgbg_changed path in skin_render.c).
- Bitmaps in a viewport are drawn after its text; viewports draw in file order.
- %ft(file,line) reads /.rockbox/<file> when the skin loads (boot / theme
  change), not live. A missing file renders nothing.
"""
import os, sys
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "theme", ".rockbox")
NAME = "TokyoWorkshop"
FONT = "Workshop"          # middle part of the font file names, e.g. 17-Workshop-Regular.fnt

# ---- palette -----------------------------------------
BG, TEXT, MUTED = "333331", "E6D8BC", "A5A39C"   # cream warmed from E9E2D0 (read as white on the LCD)
RUST, OLIVE, INDIGO, SAGE = "B5532A", "56603A", "26324F", "A3AD8F"
CARD, TRACK = "3D3D3A", "4A4A47"

# Calendar accent colours, picked per calendar with `key` in calendars.ini.
# Olive and indigo are lifted from the palette so they read on the card.
CALENDAR_COLOURS = {
    "cream": TEXT, "rust": RUST, "sage": SAGE,
    "olive": "7A8550", "indigo": "5A6A99", "sand": "C9A86A",
}

# Equaliser presets to name on the now-playing screen: (the preset's `eq precut`, name).
# Give each preset its own precut. With none listed it just says whether the EQ is on.
EQ_PRESETS = []
EQ_OTHER = "EQ on"

# Extra lines for the theme's .cfg: your own Rockbox settings, if you want the theme to set them.
CFG_EXTRA = """# Use the covers made by the sync when they are there: Rockbox shows those straight away.
album art: prefer image file
"""

# Your own values for any of the above go in theme_personal.py, next to this file.
sys.path.insert(0, HERE)
try:
    from theme_personal import *   # noqa: F401,F403
except ImportError:
    pass

# Snap the palette to colours the iPod's 16-bit (RGB565) LCD shows exactly. Rockbox dithers
# 24-bit bitmaps when it converts them but fills %Vb backgrounds with the nearest colour, so an
# unsnapped colour drew a visibly different indigo behind the sleeve letter than the tile around it.
def _q565(h):
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    snap = lambda v, n: round(round(v * n / 255) * 255 / n)   # nearest of the LCD's levels
    return f"{snap(r, 31):02X}{snap(g, 63):02X}{snap(b, 31):02X}"

BG, TEXT, MUTED, RUST, OLIVE, INDIGO, SAGE, CARD, TRACK = map(
    _q565, (BG, TEXT, MUTED, RUST, OLIVE, INDIGO, SAGE, CARD, TRACK))
CALENDAR_COLOURS = {k: _q565(v) for k, v in CALENDAR_COLOURS.items()}

def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

# ---- fonts (ids shared by both skins; 1 = UI font) ------------------------
FONTS = {
    2: f"12-{FONT}-Regular.fnt",
    3: f"12-{FONT}-SemiBold.fnt",
    4: f"14-{FONT}-Regular.fnt",
    5: f"15-{FONT}-SemiBold.fnt",
    6: f"17-{FONT}-SemiBold.fnt",
    7: f"40-{FONT}-ExtraBold.fnt",
    8: f"56-{FONT}-ExtraBold.fnt",
    9: f"64-{FONT}-Digits.fnt",
}
UI_FONT = f"17-{FONT}-Regular.fnt"

# ---- bitmaps --------------------------------------------------------------
SS = 4  # supersampling factor for anti-aliased edges

def rounded(w, h, r, fill, bg=BG, extra=None):
    """Rounded rect on a flat background, anti-aliased by supersampling."""
    im = Image.new("RGB", (w * SS, h * SS), rgb(bg))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w * SS - 1, h * SS - 1], r * SS, fill=rgb(fill))
    if extra:
        extra(d)
    return im.resize((w, h), Image.LANCZOS)

def save(im, name):
    path = os.path.join(ROOT, "wps", NAME, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im.convert("RGB").save(path, format="BMP")

def bitmaps():
    save(rounded(304, 32, 6, RUST), "sel.bmp")            # menu selection bar
    save(rounded(224, 30, 6, RUST), "sel_narrow.bmp")     # artists list bar
    save(rounded(64, 64, 10, INDIGO), "tile.bmp")         # A-Z letter tile
    # album-art corner mask: Rockbox draws album art first, then skin bitmaps, so this
    # 132x132 bitmap (magenta = transparent) rounds the art's corners to match the sleeve.
    # Transparency is on/off, so the edge is thresholded at 50% coverage, not anti-aliased.
    m = Image.new("L", (132 * SS, 132 * SS), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, 132 * SS - 1, 132 * SS - 1], 6 * SS, fill=255)
    m = m.resize((132, 132), Image.LANCZOS).point(lambda v: 255 if v >= 128 else 0)
    art = Image.new("RGB", (132, 132), rgb(BG))
    art.paste(Image.new("RGB", (132, 132), (255, 0, 255)), mask=m)
    save(art, "artmask.bmp")
    # no-art sleeve: indigo tile + short rust rule above the album name
    save(rounded(132, 132, 6, INDIGO,
                 extra=lambda d: d.rectangle([12 * SS, 97 * SS, 40 * SS - 1, 100 * SS - 1],
                                             fill=rgb(RUST))), "sleeve.bmp")
    # lock-screen event card: card fill + accent bar (rust default, one per calendar)
    def card(colour):
        return rounded(288, 48, 8, CARD,
                       extra=lambda d: d.rounded_rectangle([10 * SS, 8 * SS, 14 * SS - 1, 40 * SS - 1],
                                                           2 * SS, fill=rgb(colour)))
    save(card(RUST), "card.bmp")
    for key, colour in CALENDAR_COLOURS.items():
        save(card(colour), f"card_{key}.bmp")
    # progress bar: track (as %pb backdrop) and fill (as %pb image)
    save(rounded(292, 4, 2, TRACK), "pb_track.bmp")
    save(rounded(292, 4, 2, TEXT, bg=TRACK), "pb_fill.bmp")

    # lock glyph, 10x12, muted
    def lock(d):
        d.rounded_rectangle([1 * SS, 5 * SS, 9 * SS, 11.5 * SS], 1.5 * SS, fill=rgb(MUTED))
        d.arc([2.8 * SS, 1.2 * SS, 7.2 * SS, 7.6 * SS], 180, 360, fill=rgb(MUTED), width=int(1.4 * SS))
        d.line([2.8 * SS + 2, 4.4 * SS, 2.8 * SS + 2, 5.2 * SS], fill=rgb(MUTED), width=int(1.4 * SS))
        d.line([7.2 * SS - 3, 4.4 * SS, 7.2 * SS - 3, 5.2 * SS], fill=rgb(MUTED), width=int(1.4 * SS))
    im = Image.new("RGB", (10 * SS, 12 * SS), rgb(BG))
    lock(ImageDraw.Draw(im))
    save(im.resize((10, 12), Image.LANCZOS), "lock.bmp")

    # battery icon strip, 22x11 per frame, drawn pixel-exact (no supersampling: at this size
    # smoothing blurred the bars, and the first charging frame was indistinguishable from full).
    #   a unknown (outline)   b-f 1..5 bars (1 bar = rust, low)
    #   g charging: solid sage body with a lightning bolt cut out
    #   h plugged in, not charging (full): 5 sage bars
    BOLT = ["....##", "...##.", "..##..", ".#####", "...##.", "..##..", ".##..."]
    strip = Image.new("RGB", (22, 88), rgb(BG))
    px = strip.load()
    def rect(x0, y0, x1, y1, c):
        for yy in range(y0, y1 + 1):
            for xx in range(x0, x1 + 1):
                px[xx, yy] = rgb(c)
    for f in range(8):
        y = f * 11
        # body outline 20x11 with clipped corners, nub 2x5
        rect(1, y, 18, y, MUTED); rect(1, y + 10, 18, y + 10, MUTED)
        rect(0, y + 1, 0, y + 9, MUTED); rect(19, y + 1, 19, y + 9, MUTED)
        rect(20, y + 3, 21, y + 7, MUTED)
        if f == 6:
            rect(2, y + 2, 17, y + 8, SAGE)
            for r, row in enumerate(BOLT):
                for c, ch in enumerate(row):
                    if ch == "#":
                        px[7 + c, y + 2 + r] = rgb(BG)
            continue
        bars = 5 if f == 7 else f
        colour = SAGE if f == 7 else (RUST if f == 1 else MUTED)
        for b in range(bars):
            x = 3 + b * 3
            rect(x, y + 3, x + 1, y + 7, colour)
    save(strip, "batt.bmp")

    # play triangle, 7x8, muted
    im = Image.new("RGB", (7 * SS, 8 * SS), rgb(BG))
    ImageDraw.Draw(im).polygon([(0, 0), (7 * SS - 1, 4 * SS), (0, 8 * SS - 1)], fill=rgb(MUTED))
    save(im.resize((7, 8), Image.LANCZOS), "play.bmp")

# ---- shared skin fragments -----------------------------------------------
def font_block():
    return "\n".join(f"%Fl({i},{f})" for i, f in FONTS.items())

CLOCK = "%cH:%cM"

def batt():
    """5-step battery icon. Charger connected: charging -> bolt (g), else full sage (h).
    Otherwise %?bl buckets: unknown, 5 x 20 %, exactly 100 %."""
    return "%?bp<%?bc<%xd(Bg)|%xd(Bh)>|%?bl<%xd(Ba)|%xd(Bb)|%xd(Bc)|%xd(Bd)|%xd(Be)|%xd(Bf)|%xd(Bf)>>"

BATT_LOAD = "%xl(B,batt.bmp,0,0,8)"
WEEKDAY = "%?cw<Sunday|Monday|Tuesday|Wednesday|Thursday|Friday|Saturday>"
MONTH = "%?cm<January|February|March|April|May|June|July|August|September|October|November|December>"
DAY = "%?if(%ss(0,1,%cd),=,0)<%ss(1,1,%cd)|%cd>"   # 05 -> 5
AGENDA = "agenda/next.txt"

def lock_viewports():
    """Hold-switch 'lock screen'. Same layout in the WPS and the SBS."""
    return f"""
#--- Never shown: keeps the big digits in memory for the rest timer in training_log.lua.
#    An app can't load a font by itself, because Rockbox gives all free memory to the music.
%Vl(TimerFont,0,0,1,1,9)
#--- Lock screen (hold switch on) ---
#    First a blank full screen: it wipes the menu that was there before.
%Vl(Lock,0,0,-,-,-)%Vb({BG})
%Vl(Lock,16,15,10,12,-)
%xd(lock)
%Vl(Lock,31,14,240,14,2)%Vf({MUTED})
Locked
%Vl(Lock,282,15,22,11,-)
{batt()}
%Vl(Lock,16,36,288,62,8)
{CLOCK}
%Vl(Lock,16,99,288,16,4)%Vf({MUTED})
{WEEKDAY} {DAY} {MONTH}
#--- Next-event card. Text comes from /.rockbox/{AGENDA} (written by the calendar sync).
#    Read when the skin loads, i.e. each time the iPod is switched on.
#    Bitmaps are re-blitted every refresh pass but static text is not, so the card
#    text is wrapped in %ss (a DYNAMIC tag that outputs text) so the line repaints on
#    top each pass. A conditional like %?mh<|> does NOT work: unchanged value = no redraw.
{card_bg_viewports()}
%Vl(Card,40,138,254,14,2)%Vf({SAGE})%Vb({CARD})
%ss(0,-1,%ft({AGENDA},0))
%Vl(Card,40,153,254,18,5)%Vb({CARD})
%ss(0,-1,%ft({AGENDA},1))
#--- Now-playing line at the bottom
%Vl(LockNP,16,216,7,8,-)
%xd(play)
%Vl(LockNP,28,213,276,14,2)%Vf({MUTED})
%s%?it<%it|%fn>%?ia< · %ia>
"""

def lock_logic():
    # %?mp: 1 stopped, 2 playing, 3 paused, 4 ffwd, 5 rewind
    return (f"%Vd(Lock)%?ft({AGENDA},0)<%Vd(Card){card_choice()}>"
            "%?mp<|%Vd(LockNP)|%Vd(LockNP)|%Vd(LockNP)|%Vd(LockNP)>")

def card_bg_viewports():
    """One static viewport per card colour; which one shows is chosen in lock_logic().
    (Picking the bitmap with a per-line %if made that line repaint every refresh,
    wiping the card text drawn by the static viewports after it.)"""
    vps = ["%Vl(CardBg,16,130,288,48,-)\n%xd(card)"]
    vps += [f"%Vl(CardBg_{k},16,130,288,48,-)\n%xd(card_{k})" for k in CALENDAR_COLOURS]
    return "\n".join(vps)

def card_choice():
    expr = "%Vd(CardBg)"
    for key in reversed(list(CALENDAR_COLOURS)):
        expr = f"%?if(%ft({AGENDA},2),=,{key})<%Vd(CardBg_{key})|{expr}>"
    return expr

def lock_images():
    cards = "\n".join(f"%xl(card_{k},card_{k}.bmp,0,0)" for k in CALENDAR_COLOURS)
    return f"%xl(lock,lock.bmp,0,0)\n%xl(card,card.bmp,0,0)\n{cards}\n%xl(play,play.bmp,0,0)"

# ---- SBS: menus and lists --------------------------------------------------
# Main-menu labels as Rockbox names them (English), shown as in the mock-ups.
RELABEL = [("Database", "Library"), ("Now Playing", "Now playing"), ("Plugins", "Apps")]

def relabelled_item():
    expr = "%LT"
    for src, dst in reversed(RELABEL):
        expr = f"%?if(%LT,=,%Sx({src}))<{dst}|{expr}>"
    return f"%?if(%cs,=,1)<{expr}|%LT>"

def sbs():
    is_artists = "if(%Lt,=,%Sx(Artist))"
    return f"""# Tokyo Workshop — base skin (menus, lists, hold-switch lock screen)
# Generated by tools/build_theme.py — edit that, not this file.
%?mh<%VI(Hidden){lock_logic()}|%Vd(Header)%?{is_artists}<%VI(Narrow)%Lb(ItemNarrow,224,30)%Vd(Tile)|%VI(List)%Lb(Item,304,32)>>
{font_block()}
%xl(sel,sel.bmp,0,0)
%xl(seln,sel_narrow.bmp,0,0)
%xl(tile,tile.bmp,0,0)
{BATT_LOAD}
{lock_images()}
#
# Clear the whole screen to the background each full redraw.
%V(0,0,-,-,-)%Vb({BG})
#
#--- Header: screen title left, clock + battery right
%Vl(Header,14,7,264,14,2)%Vf({MUTED})
%?if(%cs,=,1)<Music|‹ %Lt>%ar{CLOCK}
%Vl(Header,284,9,22,11,-)
{batt()}
#
#--- Where the list goes
%Vi(List,8,28,304,210,1)
%Vi(Narrow,8,28,224,210,1)
%Vi(Hidden,-100,0,30,30,1)
#
#--- List items: rounded rust bar behind the selected one
%Vl(Item,0,0,304,32,-)
%?Lc<%xd(sel)>
%Vl(Item,12,6,280,19,1)%?Lc<%Vb({RUST})|%Vb({BG})>
%?Lc<%s>{relabelled_item()}%?Lc<%ar›>
#
%Vl(ItemNarrow,0,0,224,30,-)
%?Lc<%xd(seln)>
%Vl(ItemNarrow,12,5,200,19,1)%?Lc<%Vb({RUST})|%Vb({BG})>
%?Lc<%s>%LT%?Lc<%ar›>
#
#--- Artists: big first-letter tile for the selected artist
%Vl(Tile,244,40,64,64,-)
%xd(tile)
%Vl(Tile,246,50,60,45,7)%Vb({INDIGO})
%ac%ss(0,1,%LT)
{lock_viewports()}"""

# ---- WPS: now playing ------------------------------------------------------
def eq_label():
    expr = EQ_OTHER
    for precut, name in reversed(EQ_PRESETS):
        # %if on a numeric setting compares its list index, (value - min)/step + 1,
        # not the raw value: precut 61 reads as 62. Hence the +1.
        expr = f"%?if(%St(eq precut),=,{precut + 1})<EQ · {name}|{expr}>"
    return f"%?St(eq enabled)<{expr}|EQ off>"

def wps():
    return f"""# Tokyo Workshop — now playing (+ lock screen when hold is on)
# Generated by tools/build_theme.py — edit that, not this file.
%wd
%?mh<{lock_logic()}|%Vd(NP)%?C<%Vd(Art)|%Vd(Sleeve)>>
{font_block()}
%xl(sleeve,sleeve.bmp,0,0)
%xl(artmask,artmask.bmp,0,0)
%xl(pbtrack,pb_track.bmp,0,0)
{BATT_LOAD}
{lock_images()}
%V(0,0,-,-,-)%Vb({BG})
#
#--- Header
%Vl(NP,14,10,264,14,2)%Vf({MUTED})
Now playing · %pp of %pe%ar{CLOCK}
%Vl(NP,284,12,22,11,-)
{batt()}
#
#--- Cover art, or the indigo sleeve when there is none
%Vl(Art,14,35,132,132,-)
%Cl(0,0,132,132,c,c)%Cd
%xd(artmask)
%Vl(Sleeve,14,35,132,132,-)
%xd(sleeve)
%Vl(Sleeve,26,44,108,62,8)%Vb({INDIGO})
%?id<%ss(0,1,%id)|%?it<%ss(0,1,%it)|%ss(0,1,%fn)>>
%Vl(Sleeve,26,140,108,14,3)%Vb({INDIGO})
%?ss(13,1,%id)<%ss(0,12,%id)…|%id>
#
#--- Track info
%Vl(NP,160,71,146,19,6)
%s%?it<%it|%fn>
%Vl(NP,160,95,146,16,4)%Vf({MUTED})
%s%?ia<%ia|Unknown artist>
%Vl(NP,160,116,146,16,4)%Vf({MUTED})
%s%id%?iy< · %iy>
#
#--- Progress + times + active EQ preset
%Vl(NP,14,204,292,4,-)
%pb(0,0,292,4,image,pb_fill.bmp,backdrop,pbtrack)
# Three side-by-side viewports, no overlap: each text line repaints its own
# background, so a full-width times line would wipe the EQ label every second.
%Vl(NP,14,213,80,14,2)%Vf({MUTED})
%pc
%Vl(NP,226,213,80,14,2)%Vf({MUTED})
%ar−%pr
%Vl(NP,96,213,128,14,2)%Vf({SAGE})
%ac{eq_label()}
{lock_viewports()}"""

# ---- theme .cfg --------------------------------------------------------------
def cfg():
    return f"""# Tokyo Workshop — Rockbox theme for iPod Classic (ipod6g, 320x240)
# Generated by tools/build_theme.py. Pick via Settings > Theme Settings > Browse Theme Files.
wps: /.rockbox/wps/{NAME}.wps
sbs: /.rockbox/wps/{NAME}.sbs
font: /.rockbox/fonts/{UI_FONT}
backdrop: -
foreground color: {TEXT.lower()}
background color: {BG.lower()}
selector type: bar (color)
line selector start color: {RUST.lower()}
line selector text color: {TEXT.lower()}
show icons: off
scrollbar: off
statusbar: top
battery display: numeric
{CFG_EXTRA}"""

def write(rel, text):
    path = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)

if __name__ == "__main__":
    bitmaps()
    write(f"wps/{NAME}.sbs", sbs())
    write(f"wps/{NAME}.wps", wps())
    write(f"themes/{NAME}.cfg", cfg())
    # agenda/next.txt is written by the calendar sync, never by the theme build
    print("built", os.path.normpath(ROOT))
