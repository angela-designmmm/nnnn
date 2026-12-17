"""Reel #9 backing — DARK SPLIT style (edge-to-edge media on black, jump cuts, punch zooms,
glitch hits, kinetic hook words, typographic CTA).
Usage: python3 reel09.py <screen_recording.mov> <out.mp4>
Hook: «Каждое слово знаешь, а вместе они превращаются в кашу?»"""
from reels_fx import *
from reels_lib import wrap, F as IF_

MZ_TOP, MZ = 240, (1080, 770)
BG = (11, 11, 15)
YEL = (255, 214, 60)
HOOK = "Каждое слово знаешь, а вместе они превращаются в кашу?"
HOOK_END = 4.0

random.seed(3)
GRAIN = []
for _ in range(4):
    n = Image.effect_noise((W, H), 40).point(lambda v: max(0, min(255, int((v - 128) * 0.25 + 14))))
    GRAIN.append(Image.merge("RGB", (n, n, n.point(lambda v: v + 4))))

# ---------------- kinetic hook ----------------
F_HOOK = UB(70, "Black")
def layout_words(text, f, maxw):
    lines = wrap(text, f, maxw); lh = f.size * 1.28; out = []
    for li, l in enumerate(lines):
        x = (W - f.getlength(l)) / 2
        for w in l.split(" "):
            out.append((w, x, li * lh)); x += f.getlength(w + " ")
    return out, lh * len(lines)
HW, HH = layout_words(HOOK, F_HOOK, 960)
_wc = {}
def word_img(w, f, col, stroke=7):
    k = (w, f, col)
    if k not in _wc:
        bb = f.getbbox(w, stroke_width=stroke)
        im = Image.new("RGBA", (bb[2] - bb[0] + 20, bb[3] - bb[1] + 20), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((10 - bb[0], 10 - bb[1]), w, font=f, fill=col, stroke_width=stroke, stroke_fill=(0, 0, 0))
        _wc[k] = im
    return _wc[k]
def hook_overlay(fr, t):
    y0 = MZ_TOP + (MZ[1] - HH) / 2
    for i, (w, x, y) in enumerate(HW):
        ts = 0.05 + i * 0.17
        if t < ts: break
        e = (t - ts) / 0.14
        s = 1.45 - 0.45 * ease(e) if e < 1 else 1
        hot = "каш" in w.lower()
        img = word_img(w, F_HOOK, YEL if hot else (255, 255, 255))
        if s != 1: img = img.resize((int(img.width * s), int(img.height * s)), Image.BICUBIC)
        jx, jy = (random.uniform(-4, 4), random.uniform(-4, 4)) if hot else (0, 0)
        cx = x + F_HOOK.getlength(w) / 2; cy = y0 + y + F_HOOK.size * 0.62
        fr.alpha_composite(img, (int(cx - img.width / 2 + jx), int(cy - img.height / 2 + jy)))

# ---------------- "words melt into mush" ----------------
F_W = UB(62, "Bold"); F_M = UB(104, "Black")
WORDS = ["What", "are", "you", "going", "to", "do?"]
def merge_scene(rel):
    z = Image.new("RGBA", MZ, (16, 16, 22, 255))
    rows = [WORDS[:3], WORDS[3:]]
    pos = []
    for ri, row in enumerate(rows):
        widths = [F_W.getlength(w) for w in row]; gap = 46
        x = (MZ[0] - sum(widths) - gap * (len(row) - 1)) / 2
        for w, ww in zip(row, widths):
            pos.append((w, x + ww / 2, 250 + ri * 140)); x += ww + gap
    squeeze = ease((rel - 1.35) / 0.55)
    for i, (w, cx, cy) in enumerate(pos):
        e = (rel - 0.1 - 0.16 * i) / 0.12
        if e <= 0 or squeeze >= 1: continue
        s = (1.5 - 0.5 * ease(e) if e < 1 else 1) * (1 - 0.55 * squeeze)
        tx = cx + (MZ[0] / 2 - cx) * squeeze + random.uniform(-9, 9) * squeeze
        ty = cy + (385 - cy) * squeeze + random.uniform(-9, 9) * squeeze
        img = word_img(w, F_W, (255, 255, 255), 0)
        img = img.resize((max(1, int(img.width * s)), max(1, int(img.height * s))), Image.BICUBIC)
        if squeeze > 0: img = fade(img.filter(ImageFilter.GaussianBlur(5 * squeeze)), 1 - squeeze * 0.6)
        z.alpha_composite(img, (int(tx - img.width / 2), int(ty - img.height / 2)))
    e = (rel - 1.85) / 0.16
    if e > 0:
        s = 1.7 - 0.7 * ease(e) if e < 1 else 1
        for li, l in enumerate(["Whaddaya", "gonna do?"]):
            img = word_img(l, F_M, YEL, 0)
            img = img.resize((int(img.width * s), int(img.height * s)), Image.BICUBIC)
            z.alpha_composite(img, (int((MZ[0] - img.width) / 2), int(250 + li * 150 + 60 - img.height / 2)))
    return z.convert("RGB")

# ---------------- poster grid ----------------
GRID = [("alf", 0.5, 0.3), ("monsters_door", 0.5, 0.35), ("madagascar_orange", 0.5, 0.3),
        (None, 0, 0), ("yesman_poster", 0.4, 0.3), ("scooby_green", 0.5, 0.4)]
F_LVL = UB(28, "Bold"); F_NAME = UB(24, "Bold")
def grid_scene(rel):
    z = Image.new("RGB", MZ, (16, 16, 22)); g = 8
    cw, ch = (MZ[0] - 4 * g) // 3, (MZ[1] - 3 * g) // 2
    for i, ((name, fx, fy), (title, lvl)) in enumerate(zip(GRID, FILMS_LIST)):
        e = (rel - 0.06 * i) / 0.18
        if e <= 0: continue
        if name:
            cell = cover_focus(Image.open(P(name)).convert("RGB"), cw, ch, fx, fy)
        else:  # SpongeBob: only a small thumbnail exists
            th = THUMBS[3]
            cell = th.resize((cw, ch)).filter(ImageFilter.GaussianBlur(14))
            cell.paste(th.resize((170, 170), Image.LANCZOS), ((cw - 170) // 2, (ch - 170) // 2 - 20), rmask((170, 170), 20))
        d = ImageDraw.Draw(cell)
        d.rectangle([0, ch - 70, cw, ch], fill=(0, 0, 0))
        d.text((14, ch - 56), title, font=F_NAME, fill=(255, 255, 255))
        lw = F_LVL.getlength(lvl) + 20
        d.rectangle([cw - lw - 10, ch - 60, cw - 10, ch - 14], fill=YEL)
        d.text((cw - lw, ch - 56), lvl, font=F_LVL, fill=(0, 0, 0))
        s = 0.8 + 0.2 * ease_back(e) if e < 1 else 1
        if s != 1: cell = cell.resize((int(cw * s), int(ch * s)), Image.BICUBIC)
        col, row = i % 3, i // 3
        x = g + col * (cw + g) + (cw - cell.width) // 2; y = g + row * (ch + g) + (ch - cell.height) // 2
        z.paste(cell, (x, y))
    return z

# ---------------- CTA ----------------
F_CTA_S = IF_("Inter-Medium.otf", 38)
def fit_font(text, maxw, start=150):
    s = start
    while UB(s, "Black").getlength(text) > maxw: s -= 4
    return UB(s, "Black")
F_DATES = fit_font("26.12 — 16.01", 980)
def cta(rel):
    fr = GRAIN[int(rel * FPS) % 4].copy().convert("RGBA")
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    hits = [0.0, 0.35, 0.7, 1.2]
    def slam(img, cx, cy, t0):
        e = (rel - t0) / 0.14
        if e <= 0: return
        s = 1.6 - 0.6 * ease(e) if e < 1 else 1
        if s != 1: img = img.resize((int(img.width * s), int(img.height * s)), Image.BICUBIC)
        lay.alpha_composite(fade(img, min(1, e * 2)), (int(cx - img.width / 2), int(cy - img.height / 2)))
    slam(word_img("НОВОГОДНИЙ", UB(62, "Black"), (255, 255, 255), 0), W / 2, 300, 0.0)
    slam(word_img("КИНОМАРАФОН", UB(62, "Black"), (255, 255, 255), 0), W / 2, 380, 0.1)
    slam(word_img("26.12 — 16.01", F_DATES, YEL, 0), W / 2, 505, 0.35)
    slam(word_img("590 ₽ / $6", UB(84, "Black"), (255, 255, 255), 0), W / 2, 640, 0.7)
    e = ease((rel - 0.85) / 0.3)
    if e > 0:
        t = Image.new("RGBA", (W, 60), (0, 0, 0, 0)); s = "оплата картами РФ и зарубежными"
        ImageDraw.Draw(t).text(((W - F_CTA_S.getlength(s)) / 2, 6), s, font=F_CTA_S, fill=(190, 190, 205))
        lay.alpha_composite(fade(t, e), (0, 718))
    e = (rel - 1.2) / 0.22
    if e > 0:
        bar = Image.new("RGBA", (W, 220), YEL + (255,)); d = ImageDraw.Draw(bar)
        a = "НАПИШИ В ДИРЕКТ"; fa = UB(40, "Bold")
        d.text(((W - fa.getlength(a)) / 2, 26), a, font=fa, fill=(0, 0, 0))
        pulse = 1 + 0.04 * math.sin((rel - 1.6) * 6) if rel > 1.6 else 1
        b = word_img("«ФИЛЬМ»", UB(int(96 * pulse), "Black"), (0, 0, 0), 0)
        bar.alpha_composite(b, ((W - b.width) // 2, 140 - b.height // 2))
        lay.alpha_composite(bar, (int(-W * (1 - ease(e))), 800))
    # impact shake after each hit
    sh = 0
    for h0 in hits:
        if 0 <= rel - h0 < 0.18: sh = 16 * (1 - (rel - h0) / 0.18)
    fr.alpha_composite(lay, (int(random.uniform(-sh, sh)), int(random.uniform(-sh, sh))))
    return fr

# ---------------- shots ----------------
R = lambda a, d, crop, **k: (lambda: RecSrc(a, d, crop, MZ, k.get("src_len")))
C = lambda n, off=0, fy=0.4: (lambda: ClipSrc(n, MZ, off, fy))
I = lambda n, fx=0.5, fy=0.4: (lambda: ImgSrc(n, MZ, fx, fy))
GAPS9 = (130, 140, 720, 514)
SHOTS = [
    # hook 0–4
    (1.3, C("couch_popcorn", 0, 0.3), {}),
    (0.7, I("monsters_door", fy=0.35), {"glitch": 1}),
    (0.7, R(0.3, 0.7, PLAYER1), {}),
    (0.6, I("madagascar_beach", fy=0.45), {"glitch": 1}),
    (0.7, I("scooby_van", fy=0.25), {}),
    # «это нормально: в живой речи слова сливаются…» 4–7 (jump cut inside the scene)
    (1.6, R(0.3, 1.6, PLAYER1), {}),
    (1.4, R(1.9, 1.4, PLAYER1), {"z": 1.25}),
    # what are you going to do → whaddaya 7–11
    (4.0, "merge", {}),
    # «в учебнике медленно… в фильме как в жизни… каша» 11–16
    (2.0, C("friends_tv", 0, 0.4), {}),
    (1.0, I("madagascar_zoo", fy=0.45), {"glitch": 1}),
    (2.0, R(89.4, 2.0, PLAYER2), {"shake": 7}),
    # «короткую сцену несколько раз, с субтитрами, потом без, разбирать связки» 16–23.5
    (1.5, R(3.6, 1.5, PLAYER1), {}),
    (1.5, R(5.1, 1.5, PLAYER1), {"z": 1.3}),
    (2.0, R(85.1, 2.0, PLAYER2), {"glitch": 1}),
    (2.5, R(53.6, 2.5, GAPS9), {}),
    # «постепенно ухо привыкает» 23.5–26.5
    (1.5, C("couch_popcorn", 2.0, 0.3), {}),
    (1.5, I("madagascar_beach", fy=0.45), {}),
    # «так мы работаем на марафоне» 26.5–30.5
    (0.5, I("monsters_door", fy=0.35), {"glitch": 1}),
    (0.5, I("madagascar_orange", fy=0.2), {}),
    (0.5, I("scooby_green", fy=0.3), {"glitch": 1}),
    (0.5, I("yesman_poster", fy=0.3), {}),
    (0.5, I("alf", fy=0.4), {"glitch": 1}),
    (1.5, "grid", {}),
    (10.0, "cta", {}),
]

enc = encoder(); T = 0.0
for si, (dur, src, o) in enumerate(SHOTS):
    n = int(round(dur * FPS))
    s = src() if callable(src) else None
    for i in range(n):
        rel = i / FPS; t = T + rel
        if src == "cta":
            enc.stdin.write(cta(rel).convert("RGB").tobytes()); continue
        fr = GRAIN[i % 4].copy()
        if src == "merge": media = merge_scene(rel)
        elif src == "grid": media = grid_scene(rel)
        else:
            z = (1.0 + 0.08 * rel / dur) * o.get("z", 1.0)
            z *= 1 + 0.22 * (1 - ease(rel / 0.18))                      # punch on the cut
            a = o.get("shake", 0) + 14 * max(0, 1 - rel / 0.12)
            media = view(s.frame(rel), MZ, z, random.uniform(-a, a), random.uniform(-a, a))
            if o.get("glitch") and i < 5:
                media = slice_glitch(rgb_split(media, 26 * (1 - i / 5)), 60 * (1 - i / 5), si * 100 + i)
        if t < HOOK_END:
            media = Image.blend(media, Image.new("RGB", MZ), 0.45)
        fr.paste(media, (0, MZ_TOP))
        ImageDraw.Draw(fr).rectangle([0, MZ_TOP + MZ[1], W, MZ_TOP + MZ[1] + 7], fill=YEL)
        fr = fr.convert("RGBA")
        if t < HOOK_END: hook_overlay(fr, t)
        enc.stdin.write(fr.convert("RGB").tobytes())
    print(f"shot {si:2d} {dur:4.1f}s @ {T:5.2f}s", flush=True)
    T += n / FPS
enc.stdin.close(); enc.wait()
print("total", round(T, 2))
