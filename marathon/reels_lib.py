"""Shared renderer for marathon reel backings (talking head will be keyed in at the bottom).
Each reelNN.py defines HOOK/SEGS and calls run().
All visual content lives in the upper part of the frame (y 240..1080).

Usage: python3 reelNN.py <screen_recording.mov> <out.mp4>
(run from anywhere; posters/ and films.png are read next to this script)
"""
import subprocess, sys, random, math, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

REC, OUT = sys.argv[1], sys.argv[2]  # screen recording, output mp4
HERE = os.path.dirname(os.path.abspath(__file__))
P = lambda n: os.path.join(HERE, "posters", n + ".jpg")
W, H, FPS = 1080, 1920, 30
IF = "/usr/share/fonts/opentype/inter/"
EMOJI = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"

def F(name, size): return ImageFont.truetype(IF + name, size)
F_PLAQUE = F("Inter-SemiBold.otf", 60)
F_CARD_H = F("Inter-SemiBold.otf", 42)
F_FILM = F("Inter-SemiBold.otf", 40)
F_CHIP = F("Inter-Bold.otf", 30)
F_TITLE = F("InterDisplay-ExtraBold.otf", 84)
F_CHIP_BIG = F("Inter-Bold.otf", 44)
F_CTA_T = F("InterDisplay-Bold.otf", 58)
F_CTA_D = F("InterDisplay-ExtraBold.otf", 112)
F_CTA_P = F("InterDisplay-Bold.otf", 80)
F_CTA_S = F("Inter-Medium.otf", 40)
F_CTA_B = F("Inter-SemiBold.otf", 56)
F_EMO = ImageFont.truetype(EMOJI, 109)
ACCENT = (255, 212, 74)
INK = (20, 20, 28)

def ease(t): t = max(0.0, min(1.0, t)); return 1 - (1 - t) ** 3
def ease_back(t):
    t = max(0.0, min(1.0, t)); c = 1.6
    return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2

# ---------------- text ----------------
def is_emoji(ch): return ord(ch) >= 0x1F000
def text_w(s, f): return sum(f.size * 1.15 if is_emoji(c) else f.getlength(c) for c in s)
_emo = {}
def emoji_img(ch, sz):
    if (ch, sz) not in _emo:
        e = Image.new("RGBA", (160, 140), (0, 0, 0, 0))
        ImageDraw.Draw(e).text((0, 0), ch, font=F_EMO, embedded_color=True)
        e = e.crop(e.getbbox())
        _emo[(ch, sz)] = e.resize((sz, int(e.height * sz / e.width)), Image.LANCZOS)
    return _emo[(ch, sz)]
def draw_run(img, xy, s, f, fill):
    d = ImageDraw.Draw(img); x, y = xy; buf = ""
    for ch in s + "\0":
        if ch == "\0" or is_emoji(ch):
            if buf: d.text((x, y), buf, font=f, fill=fill); x += f.getlength(buf); buf = ""
            if ch != "\0":
                img.alpha_composite(emoji_img(ch, int(f.size * 1.05)), (int(x + f.size * .08), int(y + f.size * .08)))
                x += f.size * 1.15
        else: buf += ch
def wrap(s, f, maxw):
    lines = []
    for para in s.split("\n"):
        cur = ""
        for word in para.split(" "):
            t = (cur + " " + word).strip()
            if text_w(t, f) <= maxw or not cur: cur = t
            else: lines.append(cur); cur = word
        lines.append(cur)
    return lines

def plaque(text, k, top, f=F_PLAQUE, maxw=900, pad=(36, 26), lh=1.22):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    lines = wrap(text, f, maxw); shown, left = [], k
    for ln in lines:
        if left <= 0: break
        shown.append(ln[:left]); left -= len(ln) + 1
    if not "".join(shown).strip(): return img
    lhp = int(f.size * lh)
    fw = max(text_w(l, f) for l in lines) + 2 * pad[0]
    bw = max(text_w(l, f) for l in shown) + 2 * pad[0]
    x0 = (W - fw) / 2
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([x0, top, x0 + bw, top + lhp * len(shown) + 2 * pad[1]], radius=26, fill=(255, 255, 255))
    for i, l in enumerate(shown):
        lx = x0 + pad[0] + (fw - 2 * pad[0] - text_w(lines[i], f)) / 2   # centered on final layout
        draw_run(img, (lx, top + pad[1] + i * lhp - f.size * .02), l, f, INK + (255,))
    return img

# ---------------- images ----------------
_cache = {}
def cover(path, w, h):
    k = ("cover", path, w, h)
    if k not in _cache:
        im = Image.open(path).convert("RGB"); s = max(w / im.width, h / im.height)
        im = im.resize((math.ceil(im.width * s), math.ceil(im.height * s)), Image.LANCZOS)
        x, y = (im.width - w) // 2, (im.height - h) // 2
        _cache[k] = im.crop((x, y, x + w, y + h))
    return _cache[k]

BASE = 1.2
def fullbleed(path, rel, dur, pan=(0, 0), punch=True, dark=0.0):
    """Ken Burns over the whole frame: zoom-in + pan, with a punch on the cut."""
    base = cover(path, int(W * BASE), int(H * BASE))
    t = rel / max(dur, .1)
    k = 1.17 - 0.14 * t                      # window/frame size ratio: 1.17 -> 1.03 (zooming in)
    if punch: k *= 1 - 0.12 * (1 - ease(rel / 0.25))
    ww, wh = W * k, H * k
    cx = base.width / 2 + pan[0] * (t - .5) * (base.width - ww)
    cy = base.height / 2 + pan[1] * (t - .5) * (base.height - wh)
    cx = min(max(cx, ww / 2), base.width - ww / 2); cy = min(max(cy, wh / 2), base.height - wh / 2)
    fr = base.resize((W, H), Image.BILINEAR, box=(cx - ww / 2, cy - wh / 2, cx + ww / 2, cy + wh / 2))
    if dark: fr = Image.blend(fr, Image.new("RGB", (W, H)), dark)
    return fr.convert("RGBA")

def blurred_bg(path, rel):
    k = ("blur", path)
    if k not in _cache:
        b = cover(path, int(W * 1.1) // 4, int(H * 1.1) // 4).filter(ImageFilter.GaussianBlur(9))
        b = b.resize((int(W * 1.1), int(H * 1.1)), Image.BICUBIC)
        _cache[k] = Image.blend(b, Image.new("RGB", b.size, (10, 12, 30)), 0.45)
    b = _cache[k]; zz = 1 + 0.025 * rel
    ww, wh = b.width / zz, b.height / zz; cx, cy = b.width / 2, b.height / 2
    return b.resize((W, H), Image.BILINEAR, box=(cx - ww / 2, cy - wh / 2, cx + ww / 2, cy + wh / 2)).convert("RGBA")

# ---------------- snow ----------------
random.seed(11)
FLAKES = [(random.uniform(0, W), random.uniform(0, H), random.uniform(2, 5.5),
           random.uniform(60, 150), random.uniform(0, 6.28), random.randint(90, 200)) for _ in range(60)]
def snow(fr, t):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    for x, y, r, v, ph, a in FLAKES:
        yy = (y + v * t) % (H + 20) - 10; xx = x + 18 * math.sin(t * .8 + ph)
        d.ellipse([xx - r, yy - r, xx + r, yy + r], fill=(255, 255, 255, a))
    fr.alpha_composite(layer)

# ---------------- cards ----------------
CARD_W, CARD_CY, CARD_MAXH = 1000, 680, 720
_m = {}
def rmask(size, r=30):
    if (size, r) not in _m:
        m = Image.new("L", size, 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, size[0] - 1, size[1] - 1], r, fill=255)
        _m[(size, r)] = m
    return _m[(size, r)]
def shadow(size, r=30):
    k = ("sh", size)
    if k not in _m:
        s = Image.new("RGBA", (size[0] + 160, size[1] + 160), (0, 0, 0, 0))
        ImageDraw.Draw(s).rounded_rectangle([80, 100, 80 + size[0], 100 + size[1]], r, fill=(0, 0, 0, 170))
        _m[k] = s.filter(ImageFilter.GaussianBlur(30))
    return _m[k]

def put_card(fr, content, cy, rel, slide="up", r=30):
    """Pop/slide the card in during the first 0.3 s."""
    t = rel / 0.3
    e = ease_back(t) if t < 1 else 1
    a = ease(t * 1.5)
    cw, ch = content.size
    sc = 0.88 + 0.12 * e
    if sc != 1: content = content.resize((max(1, int(cw * sc)), max(1, int(ch * sc))), Image.BICUBIC)
    w, h = content.size
    dx = int(260 * (1 - e)) if slide == "right" else 0
    dy = int(140 * (1 - e)) if slide == "up" else 0
    x0, y0 = (W - w) // 2 + dx, int(cy - h / 2) + dy
    sh = shadow((w, h), r); m = rmask((w, h), r)
    if a < 1:
        sh = sh.copy(); sh.putalpha(sh.getchannel("A").point(lambda v: int(v * a)))
        m = m.point(lambda v: int(v * a))
    fr.alpha_composite(sh, (x0 - 80, y0 - 80))
    fr.paste(content.convert("RGB"), (x0, y0), m)

def card_size(w, h):
    cw = min(CARD_W, int(w * CARD_MAXH / h)); return cw, int(h * cw / w)

def rec_frames(a, dur, crop, src_len=None):
    x, y, w, h = crop; n = int(round(dur * FPS))
    cw, ch = card_size(w, h); sw, sh = int(cw * 1.06), int(ch * 1.06)
    p = subprocess.Popen(["ffmpeg", "-v", "quiet", "-ss", str(a), "-i", REC, "-t", str((src_len or dur) + .2),
                          "-vf", f"crop={w}:{h}:{x}:{y},fps={FPS},scale={sw}:{sh}:flags=lanczos",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    out = []
    for _ in range(n):
        raw = p.stdout.read(sw * sh * 3)
        if len(raw) < sw * sh * 3: break
        out.append(Image.frombytes("RGB", (sw, sh), raw))
    p.stdout.close(); p.wait()
    while len(out) < n: out.append(out[-1])
    return out, (cw, ch)

def kenburns(img, size, rel, dur, amt=0.06):
    z = 1 + amt * min(1, rel / max(dur, .1))
    w, h = img.width / z, img.height / z
    x, y = (img.width - w) / 2, (img.height - h) / 2
    return img.resize(size, Image.BICUBIC, box=(x, y, x + w, y + h))

# ---------------- films ----------------
FILMS_LIST = [("Alf", "B1+"), ("Monsters Inc.", "B1+"), ("Madagascar", "B1+"),
              ("SpongeBob", "A2+"), ("Yes Man", "B1+"), ("Scooby-Doo", "A2+")]
_src = Image.open(os.path.join(HERE, "films.png")).convert("RGB")
THUMBS = [_src.crop((20, 20 + 84 * i, 80, 80 + 84 * i)).resize((132, 132), Image.LANCZOS)
          .filter(ImageFilter.UnsharpMask(2, 80, 2)) for i in range(6)]
def chip_color(lvl): return (46, 160, 90) if lvl.startswith("A2") else (52, 110, 230)

def films_card(rel):
    cw, ch = CARD_W, 720
    c = Image.new("RGBA", (cw, ch), (255, 255, 255, 255)); d = ImageDraw.Draw(c)
    pm = rmask((132, 132), 22)
    for i, (name, lvl) in enumerate(FILMS_LIST):
        e = ease((rel - 0.1 - 0.08 * i) / 0.25)
        if e <= 0: continue
        col, row = i % 2, i // 2
        item = Image.new("RGBA", (470, 150), (0, 0, 0, 0))
        item.paste(THUMBS[i], (0, 8), pm)
        di = ImageDraw.Draw(item); di.text((156, 22), name, font=F_FILM, fill=INK)
        cwid = F_CHIP.getlength(lvl) + 36
        di.rounded_rectangle([156, 84, 156 + cwid, 130], 23, fill=chip_color(lvl))
        di.text((174, 89), lvl, font=F_CHIP, fill=(255, 255, 255))
        if e < 1: item.putalpha(item.getchannel("A").point(lambda v: int(v * e)))
        c.alpha_composite(item, (46 + col * 482, int(60 + row * 210 + 30 * (1 - e))))
    return c

def poster_slide(fr, path, name, lvl, rel):
    """Poster card sliding in from the right + title with level chip."""
    im = Image.open(path).convert("RGB")
    ph = 640; pw = int(im.width * ph / im.height)
    k = ("poster", path)
    if k not in _cache: _cache[k] = im.resize((int(pw * 1.05), int(ph * 1.05)), Image.LANCZOS)
    content = kenburns(_cache[k], (pw, ph), rel, 0.8, 0.05)
    put_card(fr, content, 400 + ph // 2, rel, slide="right", r=28)
    e = ease((rel - 0.05) / 0.25)
    if e > 0:
        t = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(t)
        cw = F_CHIP_BIG.getlength(lvl) + 44
        tw = F_TITLE.getlength(name) + 24 + cw
        x = (W - tw) / 2; y = 262 + 30 * (1 - e)
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(sh).text((x + 3, y + 5), name, font=F_TITLE, fill=(0, 0, 0, 160))
        t.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6)))
        d.text((x, y), name, font=F_TITLE, fill=(255, 255, 255))
        cx = x + F_TITLE.getlength(name) + 24
        d.rounded_rectangle([cx, y + 22, cx + cw, y + 86], 32, fill=chip_color(lvl))
        d.text((cx + 22, y + 28), lvl, font=F_CHIP_BIG, fill=(255, 255, 255))
        if e < 1: t.putalpha(t.getchannel("A").point(lambda v: int(v * e)))
        fr.alpha_composite(t)

# ---------------- CTA (upper part of the frame) ----------------
def cta(fr, rel):
    def fade(t0): return ease((rel - t0) / 0.35)
    panel_e = fade(0)
    pnl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(pnl).rounded_rectangle([60, 240, W - 60, 1060], 44, fill=(12, 14, 36, int(205 * panel_e)))
    fr.alpha_composite(pnl)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    def centered(text, f, y, fill, t0):
        e = fade(t0)
        if e <= 0: return
        tmp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        draw_run(tmp, ((W - text_w(text, f)) / 2, y + 26 * (1 - e)), text, f, fill + (255,))
        if e < 1: tmp.putalpha(tmp.getchannel("A").point(lambda v: int(v * e)))
        layer.alpha_composite(tmp)
    centered("Новогодний киномарафон 🎬", F_CTA_T, 280, (255, 255, 255), 0.1)
    centered("26.12 — 16.01", F_CTA_D, 370, ACCENT, 0.3)
    centered("фильмы на уровень A2–B1", F_CTA_S, 512, (225, 225, 240), 0.45)
    centered("590 ₽ / $6", F_CTA_P, 590, (255, 255, 255), 0.65)
    centered("оплата картами РФ и зарубежными", F_CTA_S, 700, (225, 225, 240), 0.8)
    e = fade(1.05)
    if e > 0:
        box = Image.new("RGBA", (W, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(box)
        l1, word = "Напиши мне в директ", "ФИЛЬМ"
        bw, bh = 820, 230; x0 = (W - bw) / 2
        d.rounded_rectangle([x0, 20, x0 + bw, 20 + bh], 30, fill=(255, 255, 255))
        d.text(((W - F_CTA_B.getlength(l1)) / 2, 50), l1, font=F_CTA_B, fill=INK)
        ww = F_CTA_B.getlength(word) + 64; cx = (W - ww) / 2
        d.rounded_rectangle([cx, 130, cx + ww, 216], 22, fill=ACCENT)
        d.text((cx + 32, 138), word, font=F_CTA_B, fill=INK)
        pulse = 1 + 0.03 * math.sin((rel - 1.6) * 5) if rel > 1.6 else 1
        s = (0.9 + 0.1 * ease_back((rel - 1.05) / 0.35)) * pulse
        box = box.resize((int(W * s), int(300 * s)), Image.BICUBIC)
        if e < 1: box.putalpha(box.getchannel("A").point(lambda v: int(v * e)))
        layer.alpha_composite(box, (int((W - box.width) / 2), int(930 - box.height / 2 + 20 * (1 - e))))
    fr.alpha_composite(layer)

# ---------------- point number badge ----------------
F_BADGE = F("InterDisplay-ExtraBold.otf", 66)
def draw_badge(fr, num, rel):
    e = ease_back(rel / 0.3) if rel < 0.3 else 1
    if e <= 0: return
    r = 50; b = Image.new("RGBA", (2 * r + 40, 2 * r + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(b)
    d.ellipse([20, 24, 20 + 2 * r, 24 + 2 * r], fill=(0, 0, 0, 90))
    b = b.filter(ImageFilter.GaussianBlur(6)); d = ImageDraw.Draw(b)
    if isinstance(num, int):
        d.ellipse([20, 20, 20 + 2 * r, 20 + 2 * r], fill=ACCENT)
        tx = str(num); bb = d.textbbox((0, 0), tx, font=F_BADGE)
        d.text((20 + r - (bb[0] + bb[2]) / 2, 20 + r - (bb[1] + bb[3]) / 2), tx, font=F_BADGE, fill=INK)
    else:
        no = num == "no"
        d.ellipse([20, 20, 20 + 2 * r, 20 + 2 * r], fill=(226, 62, 62) if no else (46, 170, 95))
        c = 20 + r
        if no:
            d.line([c - 22, c - 22, c + 22, c + 22], fill="white", width=13)
            d.line([c - 22, c + 22, c + 22, c - 22], fill="white", width=13)
        else:
            d.line([(c - 25, c + 2), (c - 7, c + 20), (c + 26, c - 18)], fill="white", width=13, joint="curve")
    sz = max(1, int(b.width * e))
    b = b.resize((sz, sz), Image.BICUBIC)
    fr.alpha_composite(b, (int(110 - sz / 2), int(275 - sz / 2)))

# ---------------- "words melt into mush" card ----------------
F_WORD = F("Inter-SemiBold.otf", 52)
F_MERGED = F("InterDisplay-ExtraBold.otf", 76)
F_ARROW = F("InterDisplay-ExtraBold.otf", 70)
def merge_card(rel, words, merged):
    cw, ch = CARD_W, 480
    c = Image.new("RGBA", (cw, ch), (255, 255, 255, 255))
    squeeze = ease((rel - 1.3) / 0.6)                 # chips slide together
    gap = 26 * (1 - squeeze) - 14 * squeeze
    widths = [F_WORD.getlength(w) + 40 for w in words]
    total = sum(widths) + gap * (len(words) - 1)
    x = (cw - total) / 2
    for i, (w, ww) in enumerate(zip(words, widths)):
        e = ease((rel - 0.1 - 0.12 * i) / 0.25)
        if e > 0:
            chip = Image.new("RGBA", (int(ww) + 4, 96), (0, 0, 0, 0)); d = ImageDraw.Draw(chip)
            d.rounded_rectangle([0, 0, ww, 92], 24, fill=(232, 238, 255))
            d.text((20, 14), w, font=F_WORD, fill=INK)
            if squeeze > 0: chip = chip.filter(ImageFilter.GaussianBlur(3 * squeeze))
            a = e * (1 - 0.45 * squeeze)
            if a < 1: chip.putalpha(chip.getchannel("A").point(lambda v: int(v * a)))
            c.alpha_composite(chip, (int(x), int(70 + 30 * (1 - e))))
        x += ww + gap
    e = ease((rel - 1.7) / 0.3)
    if e > 0:
        t = Image.new("RGBA", (cw, ch), (0, 0, 0, 0)); d = ImageDraw.Draw(t)
        d.text(((cw - F_ARROW.getlength("↓")) / 2, 178), "↓", font=F_ARROW, fill=(150, 150, 170))
        mw = F_MERGED.getlength(merged)
        d.text(((cw - mw) / 2, 280 + 20 * (1 - e)), merged, font=F_MERGED, fill=(220, 55, 70))
        if e < 1: t.putalpha(t.getchannel("A").point(lambda v: int(v * e)))
        c.alpha_composite(t)
    return c

# ---------------- crops in the screen recording ----------------
PLAYER1 = (158, 148, 984, 552)
PLAYER2 = (158, 214, 984, 552)
GAPS = (120, 140, 940, 500)
DICT = (566, 0, 618, 790)
QUIZ = (158, 160, 984, 552)

_clips = {}
def clip_frames(name, size):
    """Decode a short looping clip (clips/<name>.mp4) at card size * 1.12."""
    k = (name, size)
    if k not in _clips:
        sw, sh = int(size[0] * 1.12), int(size[1] * 1.12)
        raw = subprocess.run(["ffmpeg", "-v", "quiet", "-i", os.path.join(HERE, "clips", name + ".mp4"),
                              "-vf", f"fps={FPS},scale={sw}:{sh}:flags=lanczos", "-f", "rawvideo",
                              "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
        fs = sw * sh * 3
        _clips[k] = [Image.frombytes("RGB", (sw, sh), raw[i:i + fs]) for i in range(0, len(raw) - fs + 1, fs)]
    return _clips[k]

def clip_size(name, maxh):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                          "-of", "csv=p=0", os.path.join(HERE, "clips", name + ".mp4")], capture_output=True, text=True).stdout
    w, h = map(int, out.strip().split(","))
    cw = min(CARD_W, int(w * maxh / h)); return cw, int(h * cw / w)

def montage(names, per=0.4):
    return [(per, "full", (m, ((-1) ** i * 0.6, 0.4)), True, None) for i, m in enumerate(names)]

def run(HOOK, SEGS, HOOK_END, CTA_BG=("mu_gate", "madagascar_beach", "scooby_green", "yesman_poster")):
    """SEGS: (dur, kind, data, flash, badge). kinds: full, rec, still, clip, poster, films, merge, cta."""
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                            "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
                            "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
                            "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", OUT],
                           stdin=subprocess.PIPE)
    T = 0.0; hook_cache = {}; badge_start = {}
    for si, (dur, kind, d, flash, badge) in enumerate(SEGS):
        n = int(round(dur * FPS))
        if kind == "rec":
            frames, size = rec_frames(d[1], dur, d[2], d[3])
        if kind == "still":
            im = Image.open(P(d[1])).convert("RGB")
            maxh = d[2] if len(d) > 2 else CARD_MAXH
            cw = min(CARD_W, int(im.width * maxh / im.height)); size = (cw, int(im.height * cw / im.width))
            big = im.resize((int(size[0] * 1.12), int(size[1] * 1.12)), Image.LANCZOS)
            cy = d[3] if len(d) > 3 else CARD_CY
        if kind == "clip":
            size = clip_size(d[1], d[2] if len(d) > 2 else CARD_MAXH)
            cframes = clip_frames(d[1], size)
            cy = d[3] if len(d) > 3 else CARD_CY
            c0 = int(d[4] * FPS) if len(d) > 4 else 0      # start offset inside the loop
        for i in range(n):
            rel = i / FPS; t = T + rel
            if kind == "clip":
                fr = blurred_bg(P(d[0]), rel)
                put_card(fr, kenburns(cframes[(c0 + i) % len(cframes)], size, rel, dur, 0.12), cy, rel, slide="right")
            elif kind == "full":
                fr = fullbleed(P(d[0]), rel, dur, pan=d[1], dark=0.12 if t < HOOK_END else 0)
            elif kind == "rec":
                fr = blurred_bg(P(d[0]), rel)
                put_card(fr, kenburns(frames[i], size, rel, dur), CARD_CY, rel)
            elif kind == "still":
                fr = blurred_bg(P(d[0]), rel)
                put_card(fr, kenburns(big, size, rel, dur, 0.12), cy, rel, slide="right")
            elif kind == "poster":
                fr = blurred_bg(P(d[0]), rel)
                poster_slide(fr, P(d[0]), d[1], d[2], rel)
            elif kind == "films":
                fr = blurred_bg(P(d[0]), rel)
                put_card(fr, films_card(rel), CARD_CY, rel)
            elif kind == "merge":
                fr = blurred_bg(P(d[0]), rel)
                put_card(fr, merge_card(rel, d[1], d[2]), CARD_CY, rel)
            else:  # cta over slow cross-faded posters
                j = int(rel / 2.5); r2 = rel - j * 2.5; nb = len(CTA_BG)
                fr = fullbleed(P(CTA_BG[j % nb]), r2 + 0.5, 3.5, pan=(0, .3), punch=False, dark=0.35)
                if r2 < 0.4 and j > 0:
                    prev = fullbleed(P(CTA_BG[(j - 1) % nb]), r2 + 3.0, 3.5, pan=(0, .3), punch=False, dark=0.35)
                    fr = Image.blend(prev, fr, r2 / 0.4)
                cta(fr, rel)
            snow(fr, t)
            if t < HOOK_END:
                k = min(len(HOOK), int(t / 0.6 * len(HOOK)) + 1)
                if k not in hook_cache: hook_cache[k] = plaque(HOOK, k, 270)
                fr.alpha_composite(hook_cache[k])
            if badge:
                badge_start.setdefault(badge, t)
                draw_badge(fr, badge, t - badge_start[badge])
            if flash and rel < 0.15:
                fr = Image.blend(fr, Image.new("RGBA", (W, H), (255, 255, 255, 255)), 0.45 * (1 - rel / 0.15))
            enc.stdin.write(fr.convert("RGB").tobytes())
        print(f"seg {si:2d} {kind:6s} {dur:4.1f}s @ {T:5.2f}s", flush=True)
        T += n / FPS
    enc.stdin.close(); enc.wait()
    print("total", round(T, 2))
