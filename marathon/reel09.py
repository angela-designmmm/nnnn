"""Reel #9 backing. Usage: python3 reel09.py <screen_recording.mov> <out.mp4>
Hook: «Каждое слово знаешь, а вместе они превращаются в кашу?»"""
from reels_lib import *

HOOK = "Каждое слово знаешь, а вместе они превращаются в кашу?"
SEGS = [
    (2.0, "clip", ("couch_popcorn", "couch_popcorn", 470, 830), False, None),
    *montage(["monsters_door", "madagascar_beach", "scooby_van", "mu_gate", "yesman_poster"]),
    # «это нормально: в живой речи слова сливаются…»
    (3.0, "rec", ("monsters_door", 0.3, PLAYER1, None), False, None),
    (4.0, "merge", ("mu_bunkbed", ["What", "are", "you", "going", "to", "do?"], "Whaddaya gonna do?"), False, None),
    # «в учебнике медленно и чётко, а в фильме — как в жизни…»
    (2.0, "clip", ("friends_tv", "friends_tv"), False, None),
    (1.5, "full", ("madagascar_zoo", (0.8, 0)), True, None),
    (1.5, "rec", ("mu_bunkbed", 89.4, PLAYER2, None), False, None),
    # «что делать: короткая сцена, несколько раз, с субтитрами, потом без, разбирать связки»
    (3.0, "rec", ("monsters_door", 3.6, PLAYER1, None), False, None),
    (2.0, "rec", ("scooby_van", 85.1, PLAYER2, None), False, None),
    (2.5, "rec", ("madagascar_orange", 53.6, GAPS, None), False, None),
    # «постепенно ухо привыкает…»
    (1.5, "clip", ("couch_popcorn", "couch_popcorn", 720, 680, 2.0), False, None),
    (1.5, "full", ("madagascar_beach", (0.6, 0)), True, None),
    # «именно так мы работаем на киномарафоне»
    (0.8, "poster", ("monsters_door", "Monsters Inc.", "B1+"), True, None),
    (0.8, "poster", ("madagascar_orange", "Madagascar", "B1+"), True, None),
    (0.8, "poster", ("scooby_green", "Scooby-Doo", "A2+"), True, None),
    (1.6, "films", ("scooby_van",), False, None),
    (10.0, "cta", None, False, None),
]
run(HOOK, SEGS, HOOK_END=4.0)
