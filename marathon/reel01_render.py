"""Reel #1 for the New Year movie marathon (26.12 - 16.01).
Hook: «Включаешь фильм в оригинале, а через 5 минут переключаешь на русский?»

Usage: python3 reel01_render.py <screen_recording.mov> <films.png> <out.mp4>
"""
import subprocess, sys, random, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter

REC, FILMS, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
W, H, FPS = 1080, 1920, 30
IF = "/usr/share/fonts/opentype/inter/"
EMOJI = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"

def F(name, size): return ImageFont.truetype(IF + name, size)
F_PLAQUE = F("Inter-Medium.otf", 56)
F_CARD_H = F("Inter-SemiBold.otf", 42)
F_FILM = F("Inter-SemiBold.otf", 40)
F_CHIP = F("Inter-Bold.otf", 30)
F_CTA_T = F("InterDisplay-Bold.otf", 64)
F_CTA_D = F("InterDisplay-ExtraBold.otf", 118)
F_CTA_P = F("InterDisplay-Bold.otf", 84)
F_CTA_S = F("Inter-Medium.otf", 42)
F_CTA_B = F("Inter-SemiBold.otf", 58)
F_EMO = ImageFont.truetype(EMOJI, 109)

ACCENT = (255, 212, 74)      # warm yellow
INK = (20, 20, 28)

# ---------------- text helpers (same plaque style as previous reels) ----------------
def is_emoji(ch): return ord(ch) >= 0x1F000 or ch in "🎄🎬"

def text_w(s, f):
    return sum(f.size * 1.15 if is_emoji(c) else f.getlength(c) for c in s)

_emo = {}
def emoji_img(ch, sz):
    k = (ch, sz)
    if k not in _emo:
        e = Image.new("RGBA", (160, 140), (0, 0, 0, 0))
        ImageDraw.Draw(e).text((0, 0), ch, font=F_EMO, embedded_color=True)
        e = e.crop(e.getbbox())
        _emo[k] = e.resize((sz, int(e.height * sz / e.width)), Image.LANCZOS)
    return _emo[k]

def draw_run(img, xy, s, f, fill):
    d = ImageDraw.Draw(img); x, y = xy; buf = ""
    def flush():
        nonlocal x, buf
        if buf:
            d.text((x, y), buf, font=f, fill=fill); x += f.getlength(buf); buf = ""
    for ch in s:
        if is_emoji(ch):
            flush()
            img.alpha_composite(emoji_img(ch, int(f.size * 1.05)), (int(x + f.size * 0.08), int(y + f.size * 0.08)))
            x += f.size * 1.15
        else:
            buf += ch
    flush()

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

PAD, LH = (32, 22), 1.24
def plaque_h(text, f=F_PLAQUE, maxw=880):
    return int(f.size * LH) * len(wrap(text, f, maxw)) + 2 * PAD[1]

def plaque(text, k, top, f=F_PLAQUE, maxw=880):
    """White rounded box, black text, centered lines; typewriter cut at k chars."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    lines = wrap(text, f, maxw)
    shown, left = [], k
    for ln in lines:
        if left <= 0: break
        shown.append(ln[:left]); left -= len(ln) + 1
    if not "".join(shown).strip(): return img
    lhp = int(f.size * LH)
    fw = max(text_w(l, f) for l in lines) + 2 * PAD[0]          # final width: box doesn't jitter
    bw = max(text_w(l, f) for l in shown) + 2 * PAD[0]
    bh = lhp * len(shown) + 2 * PAD[1]
    x0 = (W - fw) / 2
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([x0, top, x0 + bw, top + bh], radius=24, fill=(255, 255, 255, 255))
    for i, l in enumerate(shown):
        draw_run(img, (x0 + PAD[0], top + PAD[1] + i * lhp - f.size * 0.02), l, f, INK + (255,))
    return img

# ---------------- background: night gradient + snow ----------------
def make_bg():
    top, bot = (16, 22, 52), (52, 24, 70)
    g = Image.new("RGB", (1, H))
    for y in range(H):
        t = y / (H - 1)
        g.putpixel((0, y), tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3)))
    bg = g.resize((W, H)).convert("RGBA")
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([W * 0.1, H * 0.25, W * 0.9, H * 0.75], fill=(255, 190, 120, 38))
    bg.alpha_composite(glow.filter(ImageFilter.GaussianBlur(160)))
    return bg
BG = make_bg()
random.seed(7)
FLAKES = [(random.uniform(0, W), random.uniform(0, H), random.uniform(2, 6.5),
           random.uniform(40, 120), random.uniform(0, 6.28), random.randint(70, 190)) for _ in range(90)]

def background(t):
    fr = BG.copy()
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    for x, y, r, v, ph, a in FLAKES:
        yy = (y + v * t) % (H + 20) - 10
        xx = x + 18 * math.sin(t * 0.8 + ph)
        d.ellipse([xx - r, yy - r, xx + r, yy + r], fill=(255, 255, 255, a))
    fr.alpha_composite(layer)
    return fr

# ---------------- screen-recording card ----------------
CARD_W = 1000
CARD_CY = 1010
CARD_MAXH = 860

def rec_frames(a, b, crop, src_len=None):
    """src_len: read only this many seconds of source, then hold the last frame."""
    x, y, w, h = crop
    n = int(round((b - a) * FPS))
    cw = min(CARD_W, int(w * CARD_MAXH / h)); ch = int(h * cw / w)
    p = subprocess.Popen(["ffmpeg", "-v", "quiet", "-ss", str(a), "-i", REC, "-t", str((src_len or b - a) + 0.2),
                          "-vf", f"crop={w}:{h}:{x}:{y},fps={FPS},scale={int(cw*1.06)}:{int(ch*1.06)}:flags=lanczos",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    sw, sh = int(cw * 1.06), int(ch * 1.06)
    out = []
    for _ in range(n):
        raw = p.stdout.read(sw * sh * 3)
        if len(raw) < sw * sh * 3: break
        out.append(Image.frombytes("RGB", (sw, sh), raw))
    p.stdout.close(); p.wait()
    while len(out) < n: out.append(out[-1])
    return out, (cw, ch)

_masks = {}
def card_mask(size):
    if size not in _masks:
        m = Image.new("L", size, 0)
        ImageDraw.Draw(m).rounded_rectangle([0, 0, size[0] - 1, size[1] - 1], radius=30, fill=255)
        _masks[size] = m
    return _masks[size]

def shadow(size):
    k = ("sh", size)
    if k not in _masks:
        s = Image.new("RGBA", (size[0] + 160, size[1] + 160), (0, 0, 0, 0))
        ImageDraw.Draw(s).rounded_rectangle([80, 95, 80 + size[0], 95 + size[1]], radius=30, fill=(0, 0, 0, 150))
        _masks[k] = s.filter(ImageFilter.GaussianBlur(28))
    return _masks[k]

def put_card(fr, content, top, appear):
    """content: RGB/RGBA image of card size. appear: 0..1 pop-in."""
    e = 1 - (1 - min(1, appear)) ** 3
    sc = 0.94 + 0.06 * e
    cw, ch = content.size
    if sc < 0.999:
        content = content.resize((int(cw * sc), int(ch * sc)), Image.BICUBIC)
    w, h = content.size
    x0, y0 = (W - w) // 2, int(top + (ch - h) / 2 + 30 * (1 - e))
    sh = shadow((w, h))
    if e < 1:
        sh = sh.copy(); sh.putalpha(sh.getchannel("A").point(lambda v: int(v * e)))
    fr.alpha_composite(sh, (x0 - 80, y0 - 80))
    m = card_mask((w, h))
    if e < 1: m = m.point(lambda v: int(v * e))
    fr.paste(content.convert("RGB"), (x0, y0), m)

def kenburns(img, size, rel, dur):
    """img is 6% larger than size; slow push-in from 100% to 106%."""
    cw, ch = size
    z = 1 + 0.06 * min(1, rel / max(dur, 0.1))
    w, h = int(img.width / z), int(img.height / z)
    x, y = (img.width - w) // 2, (img.height - h) // 2
    return img.crop((x, y, x + w, y + h)).resize(size, Image.BICUBIC)

# ---------------- films card ----------------
FILMS_LIST = [("Alf", "B1+"), ("Monsters Inc.", "B1+"), ("Madagascar", "B1+"),
              ("SpongeBob", "A2+"), ("Yes Man", "B1+"), ("Scooby-Doo", "A2+")]
_src = Image.open(FILMS).convert("RGB")
POSTERS = [_src.crop((20, 20 + 84 * i, 80, 80 + 84 * i)).resize((132, 132), Image.LANCZOS)
           .filter(ImageFilter.UnsharpMask(2, 80, 2)) for i in range(6)]

def films_card(rel):
    cw, ch = CARD_W, 760
    c = Image.new("RGBA", (cw, ch), (255, 255, 255, 255)); d = ImageDraw.Draw(c)
    hdr = "Выбираешь фильм под свой уровень"
    d.text(((cw - F_CARD_H.getlength(hdr)) / 2, 46), hdr, font=F_CARD_H, fill=INK)
    pm = Image.new("L", (132, 132), 0); ImageDraw.Draw(pm).rounded_rectangle([0, 0, 131, 131], 22, fill=255)
    for i, (name, lvl) in enumerate(FILMS_LIST):
        t = (rel - 0.25 - 0.12 * i) / 0.3
        if t <= 0: continue
        e = 1 - (1 - min(1, t)) ** 3
        col, row = i % 2, i // 2
        x = 46 + col * 482
        y = int(140 + row * 196 + 24 * (1 - e))
        item = Image.new("RGBA", (470, 150), (0, 0, 0, 0))
        item.paste(POSTERS[i], (0, 8), pm)
        di = ImageDraw.Draw(item)
        di.text((156, 22), name, font=F_FILM, fill=INK)
        chip_c = (46, 160, 90) if lvl.startswith("A2") else (52, 110, 230)
        cwid = F_CHIP.getlength(lvl) + 36
        di.rounded_rectangle([156, 84, 156 + cwid, 130], radius=23, fill=chip_c)
        di.text((174, 89), lvl, font=F_CHIP, fill=(255, 255, 255))
        if e < 1: item.putalpha(item.getchannel("A").point(lambda v: int(v * e)))
        c.alpha_composite(item, (x, y))
    return c

# ---------------- CTA ----------------
def cta(fr, rel):
    def fade(t0):
        t = (rel - t0) / 0.35
        return 0 if t <= 0 else 1 - (1 - min(1, t)) ** 3
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    def centered(text, f, y, fill, t0, img=None):
        e = fade(t0)
        if e <= 0: return
        tmp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        draw_run(tmp, ((W - text_w(text, f)) / 2, y + 26 * (1 - e)), text, f, fill + (255,))
        if e < 1: tmp.putalpha(tmp.getchannel("A").point(lambda v: int(v * e)))
        layer.alpha_composite(tmp)
    centered("Новогодний киномарафон 🎬", F_CTA_T, 330, (255, 255, 255), 0.0)
    centered("26.12 — 16.01", F_CTA_D, 470, ACCENT, 0.25)
    centered("фильмы на уровень A2 и B1", F_CTA_S, 640, (225, 225, 240), 0.4)
    centered("590 ₽ / $6", F_CTA_P, 790, (255, 255, 255), 0.6)
    centered("оплата картами РФ и зарубежными", F_CTA_S, 910, (225, 225, 240), 0.75)
    # white plaque with the call to action
    e = fade(1.0)
    if e > 0:
        box = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(box)
        l1, word = "Напиши мне в директ", "ФИЛЬМ"
        bw, bh = 860, 250
        pulse = 1 + 0.025 * math.sin(max(0, rel - 1.6) * 5) if rel > 1.6 else 1
        x0, y0 = (W - bw) / 2, 1100 + 30 * (1 - e)
        d.rounded_rectangle([x0, y0, x0 + bw, y0 + bh], radius=30, fill=(255, 255, 255))
        d.text(((W - F_CTA_B.getlength(l1)) / 2, y0 + 34), l1, font=F_CTA_B, fill=INK)
        ww = F_CTA_B.getlength(word) + 64
        cx = (W - ww) / 2
        d.rounded_rectangle([cx, y0 + 120, cx + ww, y0 + 210], radius=22, fill=ACCENT)
        d.text((cx + 32, y0 + 128), word, font=F_CTA_B, fill=INK)
        if pulse != 1:
            bb = box.crop((0, 1000, W, 1500))
            bb = bb.resize((int(W * pulse), int(500 * pulse)), Image.BICUBIC)
            box = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            box.alpha_composite(bb, (int((W - bb.width) / 2), int(1000 - (bb.height - 500) / 2)))
        if e < 1: box.putalpha(box.getchannel("A").point(lambda v: int(v * e)))
        layer.alpha_composite(box)
    fr.alpha_composite(layer)

# ---------------- timeline ----------------
# recording crops (x, y, w, h) in 1184x880 screen-recording pixels
PLAYER1 = (158, 148, 984, 552)     # Monsters Inc. scene 1 player
PLAYER2 = (158, 214, 984, 552)     # scene 2 player (Monstropolis)
GAPS = (120, 140, 940, 500)         # "Fill the gaps" exercise, typing "confident"
DICT = (566, 0, 618, 790)          # personal dictionary popup
QUIZ = (158, 160, 984, 552)        # quiz game

SEGS = [  # (dur, kind, data, plaque_text)
    (3.9, "rec", (0.3, PLAYER1), "Включаешь фильм в оригинале, а через 5 минут переключаешь на русский?"),
    (3.6, "rec", (4.2, PLAYER1), "Дело не в уровне. Смотреть кино в оригинале — это навык, и ему можно научиться"),
    (5.0, "films", None, "Поэтому я запускаю новогодний киномарафон 🎄 26 декабря — 16 января"),
    (3.2, "rec", (86.2, PLAYER2), "Смотришь сцену в оригинале…"),
    (3.8, "rec", (52.6, GAPS), "…и делаешь по ней задания"),
    (3.4, "rec", (12.6, DICT, 1.3), "Непонятное слово — сразу перевод и в личный словарик"),
    (4.8, "rec", (126.2, QUIZ), "А слова закрепляешь в играх, без зубрёжки"),
    (3.8, "rec", (89.4, PLAYER2), "Занимаешься в своём темпе, а я на связи в Telegram по любым вопросам"),
    (6.0, "cta", None, None),
]

enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                        "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
                        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", OUT],
                       stdin=subprocess.PIPE)
T = 0.0
plaque_cache = {}
for si, (dur, kind, data, text) in enumerate(SEGS):
    n = int(round(dur * FPS))
    frames, size = (None, None)
    if kind == "rec":
        a, crop = data[:2]
        frames, size = rec_frames(a, a + dur, crop, data[2] if len(data) > 2 else None)
    elif kind == "films":
        size = (CARD_W, 760)
    card_top = CARD_CY - size[1] // 2 if size else 0
    p_top = None
    if text:
        p_top = max(250, card_top - 44 - plaque_h(text))
    same_card_as_prev = si > 0 and SEGS[si - 1][1] == kind == "rec" and SEGS[si - 1][2][1] == data[1] \
        and abs(SEGS[si - 1][2][0] + SEGS[si - 1][0] - data[0]) < 0.5
    for i in range(n):
        rel = i / FPS
        fr = background(T + rel)
        if kind == "rec":
            off = SEGS[si - 1][0] if same_card_as_prev else 0
            content = kenburns(frames[i], size, rel + off, dur + off)
            put_card(fr, content, card_top, 1 if (same_card_as_prev or si == 0) else rel / 0.35)
        elif kind == "films":
            put_card(fr, films_card(rel), card_top, rel / 0.35)
        else:
            cta(fr, rel)
        if text:
            k = min(len(text), int(rel / 0.4 * len(text)) + 1)
            key = (text, k)
            if key not in plaque_cache: plaque_cache[key] = plaque(text, k, p_top)
            fr.alpha_composite(plaque_cache[key])
        enc.stdin.write(fr.convert("RGB").tobytes())
    print(f"seg {si} {kind}: {n} frames @ {T:.2f}s", flush=True)
    T += n / FPS
enc.stdin.close(); enc.wait()
print("total", round(T, 2))
