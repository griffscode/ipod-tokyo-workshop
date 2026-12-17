#!/usr/bin/env python3
"""The look of the iPod (December 2026): a riverbank from dawn to night, and heavier titles.

  build_look.py                    build it into build/look/.rockbox, to try in the simulator
  build_look.py --sky dusk         the same, with one fixed sky on the lock screen (for pictures)
  build_look.py --start 1          also write that start screen, for a firmware of your own
  build_look.py --install          build it into theme/ instead. The sync takes that folder to the
                                   iPod, so only when the preview is right. Nothing is deleted there.

In the public copy the pictures are ready-made, in tools/pictures/, and it always builds into theme/.
Letters always stand on flat colour, because Rockbox fills the box behind them.
"""
import argparse, os, re, shutil, struct, subprocess, tempfile
from PIL import Image, ImageDraw
import build_theme as T
from build_theme import BG, TEXT, MUTED, RUST, SAGE, rgb, SS

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, "build", "look", ".rockbox")
READY = os.path.join(HERE, "tools", "pictures")     # only in the public copy
PUBLIC = os.path.isdir(READY)
PICS = READY if PUBLIC else os.path.join(HERE, "build", "look", "pictures")
if PUBLIC: OUT = os.path.join(HERE, "theme", ".rockbox")
ARTISTS = getattr(T, "ARTISTS_TITLE", "%Sx(Artist)")  # what the list of artists is called
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
DELA = getattr(T, "DELA", "")      # the font for the letters in the drawings, when they are drawn again
MAGENTA = (255, 0, 255)     # Rockbox leaves this colour out
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
q = T._q565
MUSTARD, DEEP, CHARCOAL, CREAM, GREEN = q("D9A441"), q("282826"), q("333331"), q("E9E2D0"), q("7FA650")
#        sky colour, clock, quiet text, card
SKIES = {"dawn": (BG, TEXT, MUTED, q("3D3D3A")), "day": (CREAM, q("26324F"), q("5E5A50"), q("26324F")),
         "dusk": (q("4B2A3E"), TEXT, q("C9A77C"), q("3D2133")), "night": (q("26324F"), TEXT, q("A3AD8F"), q("33405F"))}
HOURS = [("night", 6), ("dawn", 9), ("day", 18), ("dusk", 21), ("night", 24)]   # until that hour
HZ = 178                    # where the kit puts the horizon on a screen of 240


def lcd(im):
    """To the colours the screen has (5-6-5 bits). Soft skies get an even grain, flat colours stay flat."""
    im = im.convert("RGB"); px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            if px[x, y] == MAGENTA: continue
            t = (BAYER[y % 4][x % 4] + .5) / 16; out = []
            for v, top in zip(px[x, y], (31, 63, 31)):
                f = v / 255 * top; n = round(f)
                n = n if abs(f - n) < .1 else min(top, int(f + t))
                out.append(round(n * 255 / top))
            px[x, y] = tuple(out)
    return im


def draw_pictures():
    """Let the design kit draw everything, once. Delete build/look/pictures to draw again."""
    with tempfile.TemporaryDirectory() as t:
        subprocess.run(["node", os.path.join(HERE, "tools", "pictures.mjs"), t], check=True, env={**os.environ, "DELA": DELA})
        os.makedirs(PICS, exist_ok=True)
        for f in sorted(os.listdir(t)):
            if not f.endswith(".html"): continue
            w = int(re.search(r"<!--(\d+)-->", open(f"{t}/{f}").read(400))[1]); shot = f"{t}/shot.png"
            # Chrome makes no window narrower than 500, so shoot wide and cut
            subprocess.run([CHROME, "--headless", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={t}/chrome", "--force-device-scale-factor=4",
                            "--window-size=600,400", "--virtual-time-budget=2000", f"--screenshot={shot}", f"file://{t}/{f}"],
                           check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
            Image.open(shot).convert("RGB").crop((0, 0, w * 4, 960)).resize((w, 240), Image.LANCZOS).save(f"{PICS}/{f[:-5]}.png")


pic = lambda n: Image.open(f"{PICS}/{n}.png").convert("RGB")


def fade(im, rows, colour, up=True):
    """Let the first (or last) rows run into a flat colour."""
    flat = Image.new("RGB", im.size, rgb(colour)); m = Image.new("L", im.size, 255); d = ImageDraw.Draw(m)
    for i in range(rows):
        y = i if up else im.height - 1 - i
        d.line([0, y, im.width, y], fill=int(255 * i / rows))
    return Image.composite(im, flat, m)


def box(w, h, r, fill, bg, extra=None):
    """Rounded corners on a colour or on a piece of a picture."""
    base = bg.resize((w * SS, h * SS)) if isinstance(bg, Image.Image) else Image.new("RGB", (w * SS, h * SS), rgb(bg))
    d = ImageDraw.Draw(base); d.rounded_rectangle([0, 0, w * SS - 1, h * SS - 1], r * SS, fill=rgb(fill))
    if extra: extra(d)
    return base.resize((w, h), Image.LANCZOS)


def keyed(w, h, paint):
    """A picture with see-through parts. Rockbox can't do half see-through, so edges are hard."""
    a = Image.new("L", (w * SS, h * SS), 0); c = Image.new("RGB", (w * SS, h * SS)); paint(ImageDraw.Draw(a), True); paint(ImageDraw.Draw(c), False)
    m = a.resize((w, h), Image.LANCZOS).point(lambda v: 255 if v >= 128 else 0); out = Image.new("RGB", (w, h), MAGENTA)
    out.paste(c.resize((w, h), Image.LANCZOS), mask=m); return out


def bitmaps(save):
    def go(w):      # the kit's round arrow, on the rust bar
        def f(d):
            cx, cy = (w - 17) * SS, 16 * SS; d.ellipse([cx - 9 * SS, cy - 9 * SS, cx + 9 * SS, cy + 9 * SS], fill=rgb(TEXT))
            d.line([(cx - 1.6 * SS, cy - 3.8 * SS), (cx + 2.2 * SS, cy), (cx - 1.6 * SS, cy + 3.8 * SS)], fill=rgb(RUST), width=int(2 * SS), joint="curve")
        return f
    for name, w in (("sel", 304), ("sel_narrow", 224), ("sel_home", 152)): save(box(w, 32, 8, RUST, BG, go(w)), name)
    for i in range(1, 6): save(pic(f"home-{i}"), f"home{i}")

    # artists: a sun that carries the first letter, over the water
    def sun(d):
        d.ellipse([4 * SS, 40 * SS, 68 * SS, 104 * SS], fill=rgb(MUSTARD))
        for i, (x, w) in enumerate(((6, 60), (16, 44), (10, 46), (22, 28))):
            col = [round(a * (1 - t) + b * t) for a, b in zip(rgb(MUSTARD), rgb(BG)) for t in (.3 + i * .17,)]
            d.rounded_rectangle([x * SS, (114 + i * 8) * SS, (x + w) * SS, (116.4 + i * 8) * SS], SS, fill=tuple(col))
    im = Image.new("RGB", (72 * SS, 150 * SS), rgb(BG)); sun(ImageDraw.Draw(im)); save(im.resize((72, 150), Image.LANCZOS), "sun")

    # now playing
    river = fade(pic("river").crop((0, 132, 320, 186)), 12, BG); river = fade(river, 6, DEEP, up=False)
    ImageDraw.Draw(river).rectangle([0, 46, 319, 47], fill=rgb(q("5A5548"))); save(river, "river")
    save(keyed(320, 54, lambda d, a: d.rectangle([0, 46 * SS, 320 * SS, 48 * SS - 1], fill=255 if a else rgb(MUSTARD))), "rail")
    def train(d, a):
        for c in range(3):
            x = c * 24; f = lambda col: 255 if a else rgb(col)
            d.rounded_rectangle([x * SS, 34 * SS, (x + 23) * SS - 1, 46 * SS - 1], 2 * SS, fill=f(CREAM))
            if not a:
                d.rectangle([x * SS, 42 * SS, (x + 23) * SS - 1, 43.6 * SS], fill=rgb(GREEN))
                for j in range(4): d.rectangle([(x + 2 + j * 5) * SS, 36 * SS, (x + 6 + j * 5) * SS - 1, 40 * SS - 1], fill=rgb(CHARCOAL))
    save(keyed(71, 54, train), "train")
    s = pic("sleeve").resize((132, 132), Image.LANCZOS); m = Image.new("L", (132 * SS, 132 * SS), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, 132 * SS - 1, 132 * SS - 1], 6 * SS, fill=255); m = m.resize((132, 132), Image.LANCZOS)
    save(Image.composite(s, Image.new("RGB", (132, 132), rgb(BG)), m), "sleeve")
    hard = Image.new("RGB", (132, 132), rgb(BG)); hard.paste(Image.new("RGB", (132, 132), MAGENTA), mask=m.point(lambda v: 255 if v >= 128 else 0)); save(hard, "artmask")

    # lock screen
    for sky, (ground, _, quiet, card) in SKIES.items():
        p = pic(f"lock-{sky}").crop((0, 110, 320, 240)); p = fade(p, 20, ground); save(p, f"lock_{sky}")
        save(box(288, 46, 8, card, p.crop((16, 76, 304, 122))), f"card_{sky}")
        def lock(d):
            d.rounded_rectangle([SS, 5 * SS, 9 * SS, 11.5 * SS], 1.5 * SS, fill=rgb(quiet)); d.arc([2.4 * SS, SS, 7.6 * SS, 8 * SS], 180, 360, fill=rgb(quiet), width=int(1.5 * SS))
            for x in (2.4, 6.1): d.rectangle([x * SS, 4 * SS, (x + 1.5) * SS, 6 * SS], fill=rgb(quiet))
        im = Image.new("RGB", (10 * SS, 12 * SS), rgb(ground)); lock(ImageDraw.Draw(im)); save(im.resize((10, 12), Image.LANCZOS), f"hold_{sky}")
    for key, colour in T.CALENDAR_COLOURS.items(): save(keyed(4, 30, lambda d, a: d.rounded_rectangle([0, 0, 4 * SS - 1, 30 * SS - 1], 2 * SS, fill=255 if a else rgb(colour))), f"bar_{key}")


def batteries():
    """The battery of the old theme, once for every background."""
    old = T.BG, T.MUTED, T.SAGE, T.RUST, T.save
    for sky, (ground, _, quiet, _) in SKIES.items():
        T.BG, T.MUTED = ground, quiet
        if sky == "day": T.SAGE, T.RUST = q("56603A"), RUST
        T.save = lambda im, name, sky=sky: name == "batt.bmp" and old[4](im, f"batt_{sky}.bmp")
        T.bitmaps(); T.SAGE, T.RUST = old[2], old[3]
    T.BG, T.MUTED, T.SAGE, T.RUST, T.save = old


# ---- the skins ---------------------------------------------------------------
TEXTFONTS = {2: f"12-{T.FONT}-Regular.fnt", 4: f"14-{T.FONT}-Regular.fnt", 5: f"15-{T.FONT}-SemiBold.fnt", 6: f"17-{T.FONT}-SemiBold.fnt"}
DELAS = {7: (18, "-l 1200 -c 1"), 8: (26, "-s 32 -l 58 -c 1"), 9: (32, "-l 591 -Ta 13 -Td 6"), 10: (52, "-s 32 -l 58 -c 2")}
NAMES = ["Database", "Playlists", "Now Playing", "Shortcuts", "Settings"]
T.RELABEL = [*T.RELABEL, ("Resume Playback", "Play on")]     # what Rockbox calls that line when nothing plays


def fonts():
    dst = os.path.join(OUT, "fonts"); os.makedirs(dst, exist_ok=True); h = {}
    for f in [*TEXTFONTS.values(), T.UI_FONT] if not OUT.startswith(os.path.join(HERE, "theme")) else []: shutil.copy(os.path.join(HERE, "theme", ".rockbox", "fonts", f), dst)
    for i, (px, rng) in DELAS.items():
        p = os.path.join(dst, f"{px}-Dela.fnt")
        conv = os.path.join(HERE, "tools", "bin", "convttf")      # without it the ready-made ones are used
        if os.path.exists(conv): subprocess.run([conv, "-X", "72", "-p", str(px), *rng.split(), "-o", p, os.path.join(HERE, "build", "fonts-src", "Dela-400.ttf")], check=True, capture_output=True)
        h[i] = struct.unpack("<4sHHH", open(p, "rb").read(10))[2]
    return h


def load(*names): return "\n".join(f"%xl({n},{n}.bmp,0,0)" for n in names)
FONTLINES = "\n".join([f"%Fl({i},{f})" for i, f in TEXTFONTS.items()] + [f"%Fl({i},{px}-Dela.fnt)" for i, (px, _) in DELAS.items()])
BATT = lambda v: re.sub(r"%xd\(B([a-h])\)", lambda m: f"%xd({v},{ord(m[1]) - 96})", T.batt())
AG = T.AGENDA


def lock(h):
    out = []
    for sky, (ground, ink, quiet, card) in SKIES.items():
        L, C, v = f"Lock_{sky}", f"Card_{sky}", f"b{sky}"
        out.append(f"""#--- Lock screen, {sky}
%Vl({L},0,0,-,110,-)%Vb({ground})
%Vl({L},0,110,320,130,-)
%xd(lock_{sky})
%Vl({L},16,14,10,12,-)
%xd(hold_{sky})
%Vl({L},31,13,240,14,2)%Vf({quiet})%Vb({ground})
%?mp<Locked|%s%?it<%it|%fn>%?ia< · %ia>|Paused · %?it<%it|%fn>|%?it<%it|%fn>|%?it<%it|%fn>>
%Vl({L},282,15,22,11,-)
{BATT(v)}
%Vl({L},14,27,300,{h[10]},10)%Vf({ink})%Vb({ground})
{T.CLOCK}
%Vl({L},16,94,288,16,4)%Vf({quiet})%Vb({ground})
{T.WEEKDAY} {T.DAY} {T.MONTH}
%Vl({C},16,186,288,46,-)
%xd(card_{sky})""")
    for k in T.CALENDAR_COLOURS: out.append(f"%Vl(Bar_{k},26,194,4,30,-)\n%xd(bar_{k})")
    for sky, (_, _, _, card) in SKIES.items():
        out.append(f"%Vl(Card_{sky},40,193,254,14,2)%Vf({SAGE})%Vb({card})\n%ss(0,-1,%ft({AG},0))\n%Vl(Card_{sky},40,208,254,18,5)%Vf({TEXT})%Vb({card})\n%ss(0,-1,%ft({AG},1))")
    return "\n".join(out)


def lock_logic(sky=None):
    bar = "%Vd(Bar_" + list(T.CALENDAR_COLOURS)[0] + ")"
    for k in T.CALENDAR_COLOURS: bar = f"%?if(%ft({AG},2),=,{k})<%Vd(Bar_{k})|{bar}>"
    show = lambda s: f"%Vd(Lock_{s})%?ft({AG},0)<%Vd(Card_{s})>"
    if sky: return show(sky) + f"%?ft({AG},0)<{bar}>"
    expr = show(HOURS[-1][0])
    for s, until in reversed(HOURS[:-1]): expr = f"%?if(%cH,<,{until})<{show(s)}|{expr}>"
    return expr + f"%?ft({AG},0)<{bar}>"


def lock_images():
    return load(*[f"{a}_{s}" for s in SKIES for a in ("lock", "card", "hold")], *[f"bar_{k}" for k in T.CALENDAR_COLOURS]) + "\n" + "\n".join(f"%xl(b{s},batt_{s}.bmp,0,0,8)" for s in SKIES)


def sbs(h, sky):
    artists = f"if(%Lt,=,{ARTISTS})"; home = f"%?if(%LT,=,%Sx(Resume Playback))<%Vd(Home3)|%Vd(Home1)>"
    for i in range(5, 1, -1): home = f"%?if(%LT,=,%Sx({NAMES[i - 1]}))<%Vd(Home{i})|{home}>"
    item = lambda n, w, sel, label: f"""%Vl({n},0,0,{w},32,-)
%?Lc<%xd({sel})>
%Vl({n},12,6,{w - 44},19,1)%?Lc<%Vb({RUST})|%Vb({BG})>
%?Lc<%s>{label}"""
    pics = "\n".join(f"%Vl(Home{i},168,0,152,240,-)\n%xd(home{i})" for i in range(1, 6))
    return f"""# Tokyo Workshop: menus, lists, lock screen
# Made by tools/build_look.py. Edit that, not this file.
%?mh<%VI(Hidden){lock_logic(sky)}|%?if(%cs,=,1)<%VI(HomeList)%Lb(ItemHome,152,32)%Vd(Home){home}|%Vd(Header)%?{artists}<%VI(Narrow)%Lb(ItemNarrow,224,32)%Vd(Sun)|%VI(List)%Lb(Item,304,32)>>>
{FONTLINES}
{load("sel", "sel_narrow", "sel_home", "sun", *[f"home{i}" for i in range(1, 6)])}
{lock_images()}
%V(0,0,-,-,-)%Vb({BG})
#--- Main menu: the time, five lines, and a picture that goes from dawn to night
%Vl(Home,14,12,104,{h[8]},8)
{T.CLOCK}
%Vl(Home,126,26,22,11,-)
{BATT("bdawn")}
%Vl(Home,16,48,140,14,2)%Vf({MUTED})
{T.WEEKDAY} {T.DAY}
{pics}
#--- Other screens: the title in the heavy letters
%Vl(Header,18,9,196,{h[7]},7)
%s%?if(%Lt,=,%Sx(Database))<Library|%Lt>
%Vl(Header,222,16,56,14,2)%Vf({MUTED})
%ar{T.CLOCK}
%Vl(Header,284,18,22,11,-)
{BATT("bdawn")}
%Vi(HomeList,8,72,152,160,1)
%Vi(List,8,44,304,192,1)
%Vi(Narrow,8,44,224,192,1)
%Vi(Hidden,-100,0,30,30,1)
{item("Item", 304, "sel", "%LT")}
{item("ItemHome", 152, "sel_home", T.relabelled_item())}
{item("ItemNarrow", 224, "sel_narrow", "%LT")}
%Vl(Sun,240,50,72,150,-)
%xd(sun)
%Vl(Sun,253,{122 - h[9] // 2},46,{h[9]},9)%Vf({CHARCOAL})%Vb({MUSTARD})
%ac%ss(0,1,%LT)
{lock(h)}
"""


def wps(h, sky):
    eq = T.eq_label()
    return f"""# Tokyo Workshop: now playing, lock screen
# Made by tools/build_look.py. Edit that, not this file.
%wd
%?mh<{lock_logic(sky)}|%Vd(NP)%?C<%Vd(Art)|%Vd(Sleeve)>>
{FONTLINES}
{load("sleeve", "artmask", "river", "rail", "train")}
{lock_images()}
%V(0,0,-,-,-)%Vb({BG})
%Vl(NP,160,30,90,14,2)%Vf({MUTED})
%pp of %pe
%Vl(NP,222,30,56,14,2)%Vf({MUTED})
%ar{T.CLOCK}
%Vl(NP,284,32,22,11,-)
{BATT("bdawn")}
%Vl(Art,14,16,132,132,-)
%Cl(0,0,132,132,c,c)%Cd
%xd(artmask)
%Vl(Sleeve,14,16,132,132,-)
%xd(sleeve)
%Vl(NP,160,66,146,19,6)
%s%?it<%it|%fn>
%Vl(NP,160,90,146,16,4)%Vf({MUTED})
%s%?ia<%ia|Unknown artist>
%Vl(NP,160,111,146,16,4)%Vf({MUTED})
%s%id%?iy< · %ss(0,4,%iy)>
#--- The song is a train crossing the river
%Vl(NP,0,160,320,54,-)
%pb(0,0,320,54,image,rail.bmp,backdrop,river,slider,train)
%Vl(NP,0,214,320,26,-)%Vb({DEEP})
%Vl(NP,14,218,70,14,2)%Vf({MUTED})%Vb({DEEP})
%pc
%Vl(NP,236,218,70,14,2)%Vf({MUTED})%Vb({DEEP})
%ar−%pr
%Vl(NP,86,218,148,14,2)%Vf({SAGE})%Vb({DEEP})
%ac%?mv(2)<Volume %pv dB|%?if(%mp,=,3)<Paused|{eq}>>
{lock(h)}
"""


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--sky", choices=SKIES); a.add_argument("--start"); a.add_argument("--install", action="store_true"); a = a.parse_args()
    global OUT
    if a.install: OUT = os.path.join(HERE, "theme", ".rockbox")
    if not os.path.isdir(PICS): draw_pictures()
    T.ROOT = OUT
    size = {}
    def save(im, name): im = lcd(im); T.save(im, name + ".bmp"); size[name] = im.width * im.height * 2
    bitmaps(save); batteries(); h = fonts()
    T.write("wps/TokyoWorkshop.sbs", sbs(h, a.sky)); T.write("wps/TokyoWorkshop.wps", wps(h, a.sky)); T.write("themes/TokyoWorkshop.cfg", T.cfg())
    used = lambda f: sum(v for k, v in size.items() if f"%xl({k}," in open(os.path.join(OUT, "wps", f)).read())
    print("memory for pictures: menus %d KB, now playing %d KB" % (used("TokyoWorkshop.sbs") // 1024, used("TokyoWorkshop.wps") // 1024))
    for f in sorted(os.listdir(PICS)):
        if f.startswith("start-"):
            im = lcd(pic(f[:-4])); im.save(os.path.join(HERE, "build", "look", f))
            if a.start and f.startswith(f"start-{a.start}"): im.save(os.path.join(HERE, "design", "bootscreen", "rockboxlogo.320x240x16.bmp")); print("start screen:", f)


if __name__ == "__main__":
    main()
