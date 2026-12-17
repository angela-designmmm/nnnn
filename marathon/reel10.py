"""Reel #10 backing — PAPER COLLAGE style (cream paper, polaroids slapped onto the table and piling up,
handwritten step notes, highlighter on the hook, cinema-ticket CTA with a rubber stamp).
Usage: python3 reel10.py <screen_recording.mov> <out.mp4>
Hook: «Смотришь с субтитрами и успеваешь только читать?»"""
from reels_fx import *
from reels_lib import wrap, F as IF_

PAPER = (243, 237, 226)
INK_ = (28, 26, 30)
RED = (205, 45, 45)
HL = (255, 222, 70)
HOOK = "Смотришь с субтитрами и успеваешь только читать?"
HOOK_END = 3.6

def make_paper():
    base = Image.new("RGB", (W, H), PAPER)
    n = Image.effect_noise((W // 2, H // 2), 30).resize((W, H), Image.BICUBIC)
    n = n.point(lambda v: int((v - 128) * 0.22 + 128))
    base = ImageChops.add(base, Image.merge("RGB", (n, n, n)), scale=1, offset=-128)
    vig = Image.new("L", (W, H), 0)
    ImageDraw.Draw(vig).ellipse([-300, -200, W + 300, H + 200], fill=255)
    vig = vig.filter(ImageFilter.GaussianBlur(220))
    return Image.composite(base, Image.blend(base, Image.new("RGB", (W, H), (205, 195, 178)), 0.6), vig)
PAPER_IMG = make_paper().convert("RGBA")

# ---------------- polaroids ----------------
B, BB = 18, 66
_sh = {}
def polaroid(content, note=None):
    w, h = content.size
    card = Image.new("RGBA", (w + 2 * B, h + B + BB), (252, 250, 246, 255))
    card.paste(content, (B, B))
    if note:
        f = CV(52); ImageDraw.Draw(card).text((B + 6, h + B + 2), note, font=f, fill=INK_)
    return card
def shadow_for(size, blur=16):
    k = (size, blur)
    if k not in _sh:
        s = Image.new("RGBA", (size[0] + 120, size[1] + 120), (0, 0, 0, 0))
        ImageDraw.Draw(s).rectangle([60, 60, 60 + size[0], 60 + size[1]], fill=(40, 30, 20, 120))
        _sh[k] = s.filter(ImageFilter.GaussianBlur(blur))
    return _sh[k]

class Ev:
    def __init__(self, t0, t1, src, cx, cy, w, ar, ang, note=None, gag=False, push=0.06):
        self.t0, self.t1, self.mk, self.cx, self.cy, self.ang = t0, t1, src, cx, cy, ang
        self.size = (w, int(w / ar)); self.note, self.gag, self.push = note, gag, push; self.s = None
    def draw(self, fr, t):
        lt = t - self.t0
        if lt < 0 or t > self.t1 + 0.35: return
        if self.s is None: self.s = self.mk(self.size)
        content = view(self.s.frame(lt), self.size, 1.0 + self.push * min(1, lt / max(.1, self.t1 - self.t0)))
        if self.gag:  # red marker keeps sweeping under the subtitle line: eyes glued to the text
            d = ImageDraw.Draw(content); w, h = self.size
            p = (lt % 0.9) / 0.9
            d.line([0.08 * w, 0.93 * h, (0.08 + 0.84 * ease(p)) * w, 0.93 * h], fill=RED, width=9)
        card = polaroid(content, self.note)
        e = lt / 0.32
        s = 1.32 - 0.32 * ease_back(e) if e < 1 else 1
        ang = self.ang + (11 * (1 - ease(e)) if e < 1 else 0)
        dy = 0
        if t > self.t1:
            lo = (t - self.t1) / 0.35; dy = 1400 * lo * lo; ang += 30 * lo
        if s != 1: card = card.resize((int(card.width * s), int(card.height * s)), Image.BICUBIC)
        sh = shadow_for(card.size, 10 + 14 * min(1, e)).rotate(ang, expand=True, resample=Image.BICUBIC)
        card = card.rotate(ang, expand=True, resample=Image.BICUBIC)
        off = int(6 + 14 * min(1, e))
        fr.alpha_composite(fade(sh, min(1, e * 3)), (int(self.cx - sh.width / 2 + off), int(self.cy + dy - sh.height / 2 + off)))
        fr.alpha_composite(fade(card, min(1, e * 4)), (int(self.cx - card.width / 2), int(self.cy + dy - card.height / 2)))
        if self.s is not None and t > self.t1 + 0.3: self.s = None

R = lambda a, crop, dur, src_len=None: (lambda size: RecSrc(a, dur, crop, size, src_len))
C = lambda n, off=0, fy=0.4: (lambda size: ClipSrc(n, size, off, fy))
I = lambda n, fx=0.5, fy=0.4: (lambda size: ImgSrc(n, size, fx, fy))
WIDE = 16 / 9

EVENTS = [
    # hook 0–3.6: friends watching, then two posters slapped around them
    Ev(0.0, 3.6, C("friends_tv", 0, 0.4), 540, 810, 640, 1.42, -3),
    Ev(1.7, 3.6, I("monsters_door", fy=0.3), 870, 900, 230, 0.7, 9),
    Ev(2.4, 3.6, I("madagascar_beach", fy=0.4), 210, 930, 230, 0.7, -10),
    # «не смотришь фильм, а читаешь книгу с картинками…» 3.6–9.6
    Ev(3.6, 9.6, R(1.0, PLAYER1, 3.0), 540, 640, 820, WIDE, -2, gag=True),
    Ev(6.6, 9.6, C("couch_popcorn", 0, 0.3), 720, 860, 420, 1.15, 6),
    Ev(8.1, 9.6, I("scooby_house", fy=0.3), 300, 900, 300, 0.75, -8),
    # «субтитры — отличный инструмент, но по шагам» 9.6–13.0
    Ev(9.6, 13.0, I("mu_gate", fy=0.35), 300, 700, 380, 0.72, -6),
    Ev(10.8, 13.0, R(88.4, PLAYER2, 2.2), 600, 720, 700, WIDE, 3),
    # шаг 1 — 13.0–17.5
    Ev(13.0, 17.5, R(3.6, PLAYER1, 4.5), 540, 650, 820, WIDE, -1.5),
    Ev(15.5, 17.5, R(12.6, DICT, 2.0, src_len=1.3), 820, 820, 300, 0.78, 7),
    # шаг 2 — 17.5–21.5
    Ev(17.5, 21.5, R(89.4, PLAYER2, 4.0), 540, 650, 820, WIDE, 2),
    Ev(20.0, 21.5, I("madagascar_zoo", fy=0.4), 250, 880, 300, 0.72, -9),
    # шаг 3 — 21.5–24.0 (scene without subtitles)
    Ev(21.5, 24.0, R(85.1, PLAYER2, 2.5), 540, 650, 820, WIDE, -2),
    # «так ты учишься понимать на слух» 24.0–27.0
    Ev(24.0, 27.0, C("friends_tv", 1.8, 0.4), 470, 680, 620, 1.42, -4),
    Ev(25.5, 27.0, I("madagascar_beach", fy=0.4), 790, 860, 300, 0.7, 8),
    # «так устроен мой киномарафон» 27.0–31.0: fan of posters
    *[Ev(27.0 + 0.4 * i, 31.0, I(n, fy=fy), x, y, 250, 0.68, a) for i, (n, fy, x, y, a) in enumerate([
        ("alf", 0.4, 190, 640, -13), ("monsters_door", 0.35, 365, 590, -6), ("madagascar_orange", 0.25, 540, 620, 1),
        ("yesman_poster", 0.3, 715, 590, 7), ("scooby_green", 0.35, 890, 640, 13)])],
]

NOTES = [  # (t0, t1, text, x, y, angle)
    (13.2, 17.5, "шаг 1", 120, 330, -7),
    (17.7, 21.5, "шаг 2", 120, 330, -7),
    (21.7, 24.0, "шаг 3", 120, 330, -7),
]
def draw_note(fr, t, t0, t1, text, x, y, ang):
    if not (t0 <= t <= t1): return
    lt = t - t0; f = CV(92)
    tw = f.getlength(text)
    im = Image.new("RGBA", (int(tw) + 120, 190), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    a = ease(lt / 0.25)
    d.text((40, 30), text, font=f, fill=RED + (int(255 * a),))
    p = ease((lt - 0.15) / 0.45)  # hand-drawn loop around the label
    if p > 0:
        d.arc([8, 18, tw + 80, 170], start=200, end=200 + 350 * p, fill=RED, width=6)
    im = im.rotate(ang, expand=True, resample=Image.BICUBIC)
    fr.alpha_composite(im, (x - 30, y - 60))

# ---------------- hook with highlighter ----------------
F_HK = UB(60, "Bold")
HL_WORDS = {"только", "читать?"}
def hook(fr, t):
    lines = wrap(HOOK, F_HK, 940); lh = F_HK.size * 1.3; y0 = 300
    d_hl = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d_tx = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    k = 0
    for li, l in enumerate(lines):
        x = (W - F_HK.getlength(l)) / 2; y = y0 + li * lh
        for w in l.split(" "):
            ww = F_HK.getlength(w)
            e = ease((t - 0.05 - 0.09 * k) / 0.2)
            if w in HL_WORDS:
                p = ease((t - 1.0) / 0.4)
                if p > 0:
                    ImageDraw.Draw(d_hl).rectangle([x - 10, y + 14, x - 10 + (ww + 34) * p, y + lh - 6], fill=HL + (235,))
            if e > 0:
                ImageDraw.Draw(d_tx).text((x, y + 18 * (1 - e)), w, font=F_HK, fill=INK_ + (int(255 * e),))
            x += F_HK.getlength(w + " "); k += 1
    fr.alpha_composite(d_hl); fr.alpha_composite(d_tx)

# ---------------- ticket CTA ----------------
F_T1 = UB(30, "Bold"); F_T2 = UB(54, "Black"); F_T4 = UB(66, "Black")
F_TS = IF_("Inter-Medium.otf", 32); F_TC = CV(64)
def fit(text, maxw, start=100):
    s = start
    while UB(s, "Black").getlength(text) > maxw: s -= 2
    return UB(s, "Black")
F_T3 = fit("26.12 — 16.01", 700)
TW, TH = 860, 720
def ticket_img(stamp_p):
    t = Image.new("RGBA", (TW, TH), (0, 0, 0, 0)); d = ImageDraw.Draw(t)
    d.rounded_rectangle([0, 0, TW - 1, TH - 1], 28, fill=(255, 250, 238))
    d.rounded_rectangle([20, 20, TW - 21, TH - 21], 18, outline=RED, width=4)
    def c(text, f, y, fill):
        d.text(((TW - f.getlength(text)) / 2, y), text, font=f, fill=fill)
    c("— БИЛЕТ —", F_T1, 52, RED)
    c("Новогодний киномарафон", fit("Новогодний киномарафон", 760, 54), 112, INK_)
    c("26.12 — 16.01", F_T3, 192, RED)
    c("фильмы на уровень A2–B1", F_TS, 312, (90, 85, 90))
    c("590 ₽ / $6", F_T4, 362, INK_)
    c("оплата картами РФ и зарубежными", F_TS, 456, (90, 85, 90))
    py = 528  # perforation with notches
    for x in range(50, TW - 50, 28): d.line([x, py, x + 14, py], fill=(170, 160, 150), width=4)
    for x in (0, TW):
        d.ellipse([x - 30, py - 30, x + 30, py + 30], fill=(0, 0, 0, 0))
    d.text((52, 572), "напиши в директ", font=F_TC, fill=INK_)
    if stamp_p > 0:
        st = Image.new("RGBA", (330, 150), (0, 0, 0, 0)); ds = ImageDraw.Draw(st)
        ds.rounded_rectangle([6, 6, 324, 144], 16, outline=RED, width=8)
        fw = UB(62, "Black"); ds.text(((330 - fw.getlength("ФИЛЬМ")) / 2, 32), "ФИЛЬМ", font=fw, fill=RED)
        n = Image.effect_noise(st.size, 90).point(lambda v: 255 if v > 70 else 120)   # rubber texture
        st.putalpha(ImageChops.multiply(st.getchannel("A"), n))
        sc = 2.2 - 1.2 * ease(stamp_p)
        st = st.resize((int(330 * sc), int(150 * sc)), Image.BICUBIC).rotate(-9, expand=True, resample=Image.BICUBIC)
        t.alpha_composite(fade(st, min(1, stamp_p * 3)), (int(695 - st.width / 2), int(625 - st.height / 2)))
    # punch the notches through (transparent)
    a = t.getchannel("A"); da = ImageDraw.Draw(a)
    for x in (0, TW): da.ellipse([x - 30, py - 30, x + 30, py + 30], fill=0)
    t.putalpha(a)
    return t
CTA_PICS = [("mu_gate", 0.35, 170, 360, -12), ("scooby_van", 0.25, 910, 380, 10),
            ("yesman_poster", 0.3, 150, 1000, 8), ("madagascar_beach", 0.4, 930, 990, -9)]
CTA_EVENTS = [Ev(31.0 + 0.12 * i, 99, I(n, fy=fy), x, y, 260, 0.7, a, push=0.02) for i, (n, fy, x, y, a) in enumerate(CTA_PICS)]
def cta(fr, t):
    rel = t - 31.0
    for ev in CTA_EVENTS: ev.draw(fr, t)
    e = rel / 0.5
    y = 650 - 1100 * (1 - ease_back(e)) if e < 1 else 650
    ang = -2.5 - 12 * (1 - ease(e)) if e < 1 else -2.5
    sp = (rel - 1.3) / 0.14
    tk = ticket_img(min(1, sp) if sp > 0 else 0)
    sh = 0
    if 0 < rel - 1.44 < 0.16: sh = 10 * (1 - (rel - 1.44) / 0.16)
    tr = tk.rotate(ang, expand=True, resample=Image.BICUBIC)
    shd = shadow_for((TW, TH), 22).rotate(ang, expand=True, resample=Image.BICUBIC)
    jx, jy = random.uniform(-sh, sh), random.uniform(-sh, sh)
    fr.alpha_composite(shd, (int(540 - shd.width / 2 + 14 + jx), int(y - shd.height / 2 + 20 + jy)))
    fr.alpha_composite(tr, (int(540 - tr.width / 2 + jx), int(y - tr.height / 2 + jy)))

TOTAL = 41.0
enc = encoder()
for i in range(int(round(TOTAL * FPS))):
    t = i / FPS
    fr = PAPER_IMG.copy()
    if t < 31.0:
        for ev in EVENTS: ev.draw(fr, t)
        for nt in NOTES: draw_note(fr, t, *nt)
        if t < HOOK_END: hook(fr, t)
    else:
        cta(fr, t)
    enc.stdin.write(fr.convert("RGB").tobytes())
    if i % 150 == 0: print(f"{t:5.1f}s", flush=True)
enc.stdin.close(); enc.wait()
print("total", TOTAL)
