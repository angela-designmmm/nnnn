"""Building blocks for the second wave of reels (styles differ from reels_lib's card+snow look).
Sources (screen recording, looping GIF clips, posters) are produced at any target size,
with 10% headroom so shots can punch/zoom/shake.
"""
import subprocess, math, random, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
from reels_lib import (W, H, FPS, REC, OUT, HERE, P, ease, ease_back, F, INK, ACCENT,
                       THUMBS, FILMS_LIST, chip_color, rmask)

FD = os.path.join(HERE, "fonts")
_fc = {}
def UB(size, w="Black"):
    k = ("ub", size, w)
    if k not in _fc:
        f = ImageFont.truetype(os.path.join(FD, "Unbounded.ttf"), size); f.set_variation_by_name(w); _fc[k] = f
    return _fc[k]
def CV(size, w="Bold"):
    k = ("cv", size, w)
    if k not in _fc:
        f = ImageFont.truetype(os.path.join(FD, "Caveat.ttf"), size); f.set_variation_by_name(w); _fc[k] = f
    return _fc[k]

HEAD = 1.1   # headroom factor of source frames

def cover_focus(im, w, h, fx=0.5, fy=0.5):
    s = max(w / im.width, h / im.height)
    im = im.resize((math.ceil(im.width * s), math.ceil(im.height * s)), Image.LANCZOS)
    x = int((im.width - w) * fx); y = int((im.height - h) * fy)
    return im.crop((x, y, x + w, y + h))

def _aspect_crop(crop, ar):
    x, y, w, h = crop
    if w / h > ar: nw = int(h * ar); x += (w - nw) // 2; w = nw
    else: nh = int(w / ar); y += (h - nh) // 2; h = nh
    return x, y, w, h

class RecSrc:
    """Piece of the screen recording, cropped to the target aspect."""
    def __init__(self, start, dur, crop, size, src_len=None):
        bw, bh = int(size[0] * HEAD), int(size[1] * HEAD)
        x, y, w, h = _aspect_crop(crop, size[0] / size[1])
        n = int(round(dur * FPS)) + 2
        p = subprocess.Popen(["ffmpeg", "-v", "quiet", "-ss", str(start), "-i", REC, "-t", str((src_len or dur) + .3),
                              "-vf", f"crop={w}:{h}:{x}:{y},fps={FPS},scale={bw}:{bh}:flags=lanczos",
                              "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
        self.f = []
        for _ in range(n):
            raw = p.stdout.read(bw * bh * 3)
            if len(raw) < bw * bh * 3: break
            self.f.append(Image.frombytes("RGB", (bw, bh), raw))
        p.stdout.close(); p.wait()
    def frame(self, rel): return self.f[min(int(rel * FPS), len(self.f) - 1)]

class ClipSrc:
    """Looping GIF-like clip from clips/<name>.mp4."""
    _cache = {}
    def __init__(self, name, size, offset=0.0, fy=0.5):
        bw, bh = int(size[0] * HEAD), int(size[1] * HEAD)
        k = (name, bw, bh, fy)
        if k not in ClipSrc._cache:
            path = os.path.join(HERE, "clips", name + ".mp4")
            pr = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                 "stream=width,height", "-of", "csv=p=0", path], capture_output=True, text=True).stdout
            w, h = map(int, pr.strip().split(","))
            x, y, cw, ch = _aspect_crop((0, 0, w, h), size[0] / size[1])
            if ch < h: y = int((h - ch) * fy)
            raw = subprocess.run(["ffmpeg", "-v", "quiet", "-i", path, "-vf",
                                  f"crop={cw}:{ch}:{x}:{y},fps={FPS},scale={bw}:{bh}:flags=lanczos",
                                  "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
            fs = bw * bh * 3
            ClipSrc._cache[k] = [Image.frombytes("RGB", (bw, bh), raw[i:i + fs]) for i in range(0, len(raw) - fs + 1, fs)]
        self.f = ClipSrc._cache[k]; self.o = int(offset * FPS)
    def frame(self, rel): return self.f[(self.o + int(rel * FPS)) % len(self.f)]

class ImgSrc:
    _cache = {}
    def __init__(self, name, size, fx=0.5, fy=0.5):
        bw, bh = int(size[0] * HEAD), int(size[1] * HEAD)
        k = (name, bw, bh, fx, fy)
        if k not in ImgSrc._cache:
            ImgSrc._cache[k] = cover_focus(Image.open(P(name)).convert("RGB"), bw, bh, fx, fy)
        self.im = ImgSrc._cache[k]
    def frame(self, rel): return self.im

def view(big, size, z=1.0, dx=0, dy=0):
    """z=1: whole headroom frame; z=HEAD: 1:1 centre crop; bigger z zooms further."""
    ww, wh = big.width / z, big.height / z
    cx = big.width / 2 + dx; cy = big.height / 2 + dy
    cx = min(max(cx, ww / 2), big.width - ww / 2); cy = min(max(cy, wh / 2), big.height - wh / 2)
    return big.resize(size, Image.BILINEAR, box=(cx - ww / 2, cy - wh / 2, cx + ww / 2, cy + wh / 2))

def rgb_split(im, amt):
    r, g, b = im.split()
    r = ImageChops.offset(r, int(amt), 0); b = ImageChops.offset(b, -int(amt), 0)
    return Image.merge("RGB", (r, g, b))

def slice_glitch(im, amt, seed):
    rnd = random.Random(seed); out = im.copy()
    for _ in range(6):
        y = rnd.randint(0, im.height - 40); h = rnd.randint(12, 60)
        band = im.crop((0, y, im.width, y + h))
        out.paste(ImageChops.offset(band, rnd.randint(-int(amt), int(amt)), 0), (0, y))
    return out

def fade(im, a):
    if a >= 1: return im
    im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * max(0, a)))); return im

def encoder():
    return subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                             "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                             "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
                             "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-maxrate", "14M", "-bufsize", "28M", "-pix_fmt", "yuv420p",
                             "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", OUT],
                            stdin=subprocess.PIPE)

# crops in the 1184x880 screen recording
PLAYER1 = (158, 148, 984, 552)
PLAYER2 = (158, 214, 984, 552)
GAPS = (120, 140, 940, 500)
DICT = (566, 0, 618, 790)
QUIZ = (158, 160, 984, 552)
