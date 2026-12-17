"""Reel #10 backing. Usage: python3 reel10.py <screen_recording.mov> <out.mp4>
Hook: «Смотришь с субтитрами и успеваешь только читать?»"""
from reels_lib import *

HOOK = "Смотришь с субтитрами и успеваешь только читать?"
SEGS = [
    (2.0, "clip", ("friends_tv", "friends_tv", 470, 830), False, None),
    *montage(["mu_gate", "scooby_van", "madagascar_beach", "monsters_door"]),
    # «ты не смотришь фильм, а читаешь книгу с картинками…»
    (3.0, "rec", ("monsters_door", 1.0, PLAYER1, None), False, None),
    (1.5, "clip", ("couch_popcorn", "couch_popcorn"), False, None),
    (1.5, "full", ("scooby_house", (0, 0.5)), True, None),
    # «субтитры — отличный инструмент, но только по шагам»
    (1.2, "full", ("mu_gate", (0, 0.6)), True, None),
    (2.3, "rec", ("mu_bunkbed", 88.4, PLAYER2, None), False, None),
    # 1 — с английскими субтитрами, разбираешь слова
    (2.5, "rec", ("monsters_door", 3.6, PLAYER1, None), False, 1),
    (2.0, "rec", ("scooby_van", 12.6, DICT, 1.3), False, 1),
    # 2 — пересматриваешь, больше слушаешь
    (2.5, "rec", ("mu_bunkbed", 89.4, PLAYER2, None), False, 2),
    (1.5, "full", ("madagascar_zoo", (0.8, 0)), True, 2),
    # 3 — без субтитров
    (2.5, "rec", ("madagascar_beach", 85.1, PLAYER2, None), False, 3),
    # «так ты учишься понимать на слух»
    (1.5, "clip", ("friends_tv", "friends_tv", 720, 680, 1.8), False, None),
    (1.5, "full", ("madagascar_beach", (0.6, 0)), True, None),
    # «так устроен мой киномарафон»
    (0.8, "poster", ("alf", "Alf", "B1+"), True, None),
    (0.8, "poster", ("yesman_poster", "Yes Man", "B1+"), True, None),
    (0.8, "poster", ("scooby_green", "Scooby-Doo", "A2+"), True, None),
    (1.6, "films", ("scooby_van",), False, None),
    (10.0, "cta", None, False, None),
]
run(HOOK, SEGS, HOOK_END=3.6)
