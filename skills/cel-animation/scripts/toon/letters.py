"""Letters painted with our own brush. A computer font would kill the look, so every letter is a few strokes, written as points.

    from toon.letters import write, width, block, fit, title
    write(c, "TEA ROOM", 0, 0, 120, "paper", align="center")          one line. (x, y): its place on the base line; h: height of a capital. -> width
    write(c, "back at five", 0, 0, 60, hand="note")                   hand="sign": a sign painter's bold brush. hand="note": quick handwriting
    block(c, text, x, y, h, wide, hand="note")                        many words, broken into lines. y: base line of the first one. -> y of the last one
    h, lines = fit(text, wide, high, lines=2)                         the largest height at which the words fill a box
    title(c, "The Last Tram", x, y, 300)                              theatrical letters with a drop side. small letters become smaller capitals
    write(c, "STAGE 1", 0, 0, 300, "paper", hand="title")             the same fat letters, but flat: for a stage door

There are A-Z a-z 0-9 . , : ; ! ? ' " - / % & ( ) + #. Another sign is refused; to add one, write its strokes into SIGN and NOTE below.
A letter that comes back is never the same drawing: each has three variants, and `seed` says which one comes first. The same call gives the
same drawing, so nothing boils. Letters are spaced by eye: the white between two of them is measured, not their boxes.
A line that was written once costs nothing the second time. title() takes about a second: paint it into a place, or hold it."""
import math
from functools import lru_cache

import numpy as np
import skia as sk

from . import pen
from .pen import noise, rnd, wash

# ------------------------------------------------------------------ the skeletons
# x goes right, y goes DOWN: 0 is the top of a capital, 100 the base line. "|" lifts the brush. "!" is a corner. a "." stroke is a dab.
# Where a letter has two forms, "//" stands between them: the hand uses both.
SIGN = {
    "A": "39,0 26,44 3,101 | 35,2 51,46 72,99 | 13,71 38,69 62,66 // 36,0 25,40 4,100 | 34,1 49,40 73,101 | 14,67 40,68 63,65",
    "B": "9,2 7,50 9,99 | 3,4 34,0 52,12 48,33 12,48 | 12,48 46,46 62,66 54,90 3,99",
    "C": "62,18 52,4 36,0 18,9 6,32 5,62 15,87 34,100 52,97 66,83 // 63,21 51,4 35,1 18,12 7,34 5,60 13,86 30,100 50,99 67,87",
    "D": "10,2 8,50 9,98 | 1,4 24,1 46,7 62,27 66,54 56,80 38,95 2,99",
    "E": "10,3 7,50 10,97 | 5,4 30,3 53,0 | 8,50 26,49 43,45 | 6,98 32,98 56,93 // 11,2 8,50 9,97 | 7,5 32,2 52,3 | 8,47 28,48 46,46 | 7,97 34,96 55,97",
    "F": "10,3 9,50 7,101 | 4,5 30,3 54,0 | 9,50 28,49 45,45",
    "G": "63,17 52,4 36,0 18,9 6,32 5,62 15,87 33,100 50,97 62,84 66,58 | 40,60 54,59 73,55 // 62,16 50,3 34,1 17,10 6,34 5,60 14,86 32,100 51,96 63,82 65,57 | 38,58 53,58 72,57",
    "H": "9,1 7,50 9,100 | 60,0 58,50 61,99 | 8,52 34,51 58,47 // 10,0 8,50 7,99 | 59,2 60,50 58,101 | 8,49 34,50 59,49",
    "I": "9,0 7,50 9,100 // 8,1 9,50 7,100",
    "J": "42,0 43,58 36,90 18,100 2,85",
    "K": "9,1 7,50 9,100 | 58,1 36,32 9,57 | 26,43 42,68 65,100",
    "L": "10,0 7,50 9,97 | 5,98 30,97 53,92 // 8,0 9,50 8,96 | 5,97 28,98 52,95",
    "M": "14,2 10,50 3,100 | 13,3 28,38 44,74 | 76,2 60,38 44,72 | 75,3 79,50 84,100",
    "N": "10,2 9,50 8,101 | 9,3 34,48 61,97 | 62,0 61,50 62,98",
    "O": "48,3 28,1 10,16 4,48 11,82 28,99 47,98 | 28,4 45,0 62,12 71,46 65,80 49,99 29,99 // 46,2 29,2 12,18 5,53 13,86 30,100 48,98 | 26,5 43,0 61,10 70,42 65,78 50,98 30,100",
    "P": "10,2 9,50 7,101 | 3,5 36,0 57,15 54,41 36,56 9,58",
    "Q": "48,3 28,1 10,16 4,48 11,82 28,99 47,98 | 28,4 45,0 62,12 71,46 65,80 49,99 29,99 | 42,72 57,90 78,104",
    "R": "10,2 9,50 7,100 | 3,5 36,0 56,14 52,38 34,51 9,54 | 29,52 45,74 67,101 // 9,2 8,50 9,100 | 3,3 35,2 55,18 49,42 30,52 10,52 | 30,51 42,76 64,99",
    "S": "58,14 42,1 19,3 7,20 15,39 38,51 57,66 55,88 34,100 12,98 1,84 // 55,17 41,2 20,2 8,17 13,37 37,49 58,64 57,87 37,100 14,99 2,87",
    "T": "0,6 32,3 66,2 | 33,4 31,50 33,101 // 1,2 34,4 65,4 | 34,3 33,50 31,100",
    "U": "8,0 6,30 6,60 13,87 32,100 51,89 59,60 60,0 // 7,1 7,34 8,64 16,90 34,99 51,86 58,56 58,0",
    "V": "2,0 18,48 34,99 | 66,0 50,48 34,98",
    "W": "2,0 11,50 23,98 | 45,22 35,60 23,97 | 44,22 54,60 66,98 | 88,0 78,50 66,97",
    "X": "4,1 32,46 65,100 | 62,0 34,48 2,100",
    "Y": "2,0 17,28 33,54 | 65,0 49,29 33,54 | 33,52 32,76 33,101",
    "Z": "4,5 32,4 60,3 | 59,4 32,48 4,96 | 3,97 34,97 62,93",
    "0": "38,2 23,2 9,18 4,50 9,82 22,99 38,98 | 22,4 35,0 50,14 57,48 52,82 39,99 23,99",
    "1": "2,24 14,14 24,1 | 24,2 22,50 24,100",
    "2": "5,24 14,5 34,0 52,13 49,36 28,64 5,95 | 4,97 32,97 60,92",
    "3": "5,14 21,1 43,4 50,22 38,42 20,47 | 20,47 47,50 58,70 48,92 24,101 2,87",
    "4": "40,0 22,38 3,69 | 3,70 34,69 67,65 | 47,36 46,70 47,101",
    "5": "14,4 11,26 10,44 | 13,4 34,4 55,0 | 10,44 35,37 55,53 53,82 32,99 3,90",
    "6": "51,4 33,10 16,32 7,60 9,84 23,99 41,98 54,86 56,69 47,54 32,49 18,55 9,69",
    "7": "2,5 30,4 58,3 | 57,5 40,46 24,101",
    "8": "50,15 42,3 28,0 14,6 10,20 18,36 33,46 49,59 56,75 48,93 30,100 12,94 5,79 12,61 28,49 43,38 51,25 50,13",
    "9": "51,33 41,46 26,50 11,43 4,27 11,10 27,1 43,6 53,23 53,49 43,77 17,100",
    ".": "5,93 14,95 .",
    ",": "10,92 9,106 0,118",
    ":": "6,40 15,42 . | 5,92 14,94 .",
    ";": "7,40 16,42 . | 10,92 9,106 0,118",
    "!": "12,0 11,36 8,66 | 5,93 14,95 .",
    "?": "3,18 16,2 38,1 51,16 45,35 27,48 25,68 | 21,94 30,96 .",
    "'": "11,-2 9,14 4,34",
    '"': "11,-1 10,14 6,31 | 35,-2 33,13 29,30",
    "-": "2,56 18,55 34,53",
    "/": "44,-5 24,50 2,106",
    "%": "22,2 7,10 6,34 20,42 34,32 33,10 20,2 | 72,2 46,48 18,100 | 72,58 57,66 56,90 70,98 84,88 83,66 70,58",
    "&": "76,97 48,66 22,30 24,6 42,0 54,14 44,34 14,58 6,82 22,100 46,94 70,56",
    "(": "28,-6 10,20 4,52 11,86 30,108",
    ")": "4,-6 22,20 28,52 21,86 2,108",
    "+": "4,56 28,55 52,52 | 29,28 28,54 28,82",
    "#": "28,10 22,50 14,92 | 56,8 50,50 42,90 | 4,38 34,37 66,34 | 1,68 32,67 63,64",
}
# the sign painter's small letters: as bold as the capitals, 66 high
LOW = {
    "a": "42,42 22,36 7,52 5,80 19,99 36,90 43,66 | 45,37 43,70 46,100",
    "b": "9,0 7,50 9,98 | 9,58 26,37 46,46 50,74 36,98 10,95",
    "c": "46,48 32,35 13,43 5,70 15,95 33,100 48,88",
    "d": "42,44 22,36 7,52 5,80 19,99 36,90 43,66 | 46,0 44,50 47,100",
    "e": "6,70 28,68 47,60 40,40 21,37 6,56 7,84 23,100 47,89",
    "f": "42,10 28,0 16,14 15,56 13,101 | 1,41 18,40 38,37",
    "g": "42,42 22,36 7,52 5,78 19,95 36,86 43,62 | 45,37 44,84 38,120 18,130 3,118",
    "h": "9,0 7,50 9,100 | 9,62 24,39 42,42 47,64 47,100",
    "i": "9,38 7,70 9,100 | 5,13 14,15 .",
    "j": "22,38 22,90 14,122 -3,126 | 18,13 27,15 .",
    "k": "9,0 7,50 9,100 | 45,38 28,58 9,73 | 22,64 34,82 50,100",
    "l": "9,0 7,50 9,100",
    "m": "9,38 8,70 8,100 | 9,62 22,40 36,43 40,64 39,100 | 40,62 54,40 68,43 72,64 72,100",
    "n": "9,38 8,70 8,100 | 9,62 24,40 41,42 47,64 47,100",
    "o": "35,38 20,38 8,50 5,70 10,88 23,99 37,98 | 20,39 33,36 46,46 52,66 48,87 37,99 21,99",
    "p": "9,38 8,84 7,132 | 9,56 26,37 46,46 50,72 36,97 10,92",
    "q": "42,42 22,36 7,52 5,80 19,99 36,90 43,66 | 45,37 44,84 45,132",
    "r": "9,38 8,70 8,100 | 9,62 21,42 40,40",
    "s": "42,46 28,35 11,42 11,59 28,68 44,78 40,96 20,101 3,90",
    "t": "19,12 17,60 23,94 42,96 | 2,40 20,39 40,36",
    "u": "8,38 6,72 14,98 32,95 43,72 | 45,37 43,70 46,100",
    "v": "3,38 14,68 26,99 | 49,38 38,68 26,98",
    "w": "3,38 11,68 20,98 | 37,48 28,72 20,97 | 36,48 45,72 53,98 | 70,38 62,68 53,97",
    "x": "4,38 25,66 50,100 | 48,37 26,68 2,100",
    "y": "3,38 14,66 27,94 | 50,38 36,86 20,124 2,131",
    "z": "4,41 24,41 45,39 | 45,40 25,68 4,97 | 3,98 26,97 49,94",
}
# quick handwriting: a word is written almost without lifting the pen, strokes run out to the right
NOTE = {
    "a": "38,50 24,43 9,55 5,80 14,98 27,93 38,73 42,47! 41,80 47,99 57,90 // 40,53 27,44 11,53 5,76 12,97 27,95 39,74 42,49! 42,82 49,98 58,92",
    "b": "11,2 8,50 7,96! 9,70 21,49 36,51 42,72 33,94 17,99 7,90",
    "c": "38,54 27,43 12,51 5,75 14,97 30,98 45,85",
    "d": "38,52 25,43 10,54 4,79 13,98 26,94 38,72 46,0! 42,50 43,86 50,99 59,90",
    "e": "7,75 26,70 38,57 31,44 16,46 6,63 7,86 19,99 34,96 47,83 // 6,72 25,71 39,60 34,45 19,44 6,60 5,82 17,98 33,97 48,86",
    "f": "42,12 32,0 19,9 15,42 12,103 | 0,48 16,47 35,43",
    "g": "38,50 25,43 10,54 5,78 14,96 27,91 38,71 42,47! 42,96 35,126 17,132 4,119",
    "h": "11,2 8,50 6,100! 10,72 22,51 34,51 38,68 37,90 44,99 53,90",
    "i": "8,48 6,80 13,99 23,89 | 11,23 13,27 .",
    "j": "19,48 18,104 9,128 -8,124 | 22,23 24,27 .",
    "k": "11,2 8,50 6,100 | 36,47 22,62 8,73 | 17,68 28,86 43,100",
    "l": "11,2 8,50 8,86 15,99 25,90",
    "m": "6,47 7,72 5,100! 9,68 19,50 27,51 30,68 28,100! 32,68 42,50 50,51 53,68 52,90 59,99 68,90",
    "n": "6,47 7,72 5,100! 9,70 21,50 32,50 37,66 36,90 43,99 52,90 // 5,49 7,74 6,100! 11,68 24,49 34,53 37,72 36,92 44,98 53,88",
    "o": "26,44 10,52 4,75 13,97 30,97 42,78 39,54 25,44 16,50 // 24,45 9,55 5,78 15,98 32,95 42,74 37,51 22,45",
    "p": "8,48 8,90 4,134 | 8,66 20,47 35,50 41,71 33,93 18,99 7,89",
    "q": "38,50 25,43 10,54 5,79 14,97 27,92 38,72 42,47! 42,100 39,134 52,122",
    "r": "6,47 8,74 6,100! 10,70 20,50 34,48 // 5,48 8,72 7,100! 9,72 18,52 33,50",
    "s": "32,52 21,43 9,50 11,64 25,73 32,86 24,98 11,99 1,91 // 34,50 22,44 10,53 13,65 27,75 32,87 25,99 11,99 2,93",
    "t": "19,16 14,60 15,89 23,99 34,91 | 0,48 16,47 34,43 // 17,18 14,62 16,92 24,98 34,90 | 1,45 16,46 35,45",
    "u": "6,48 4,78 11,98 24,95 37,76 41,48! 40,82 46,99 56,90",
    "v": "3,47 12,76 19,98! 29,72 41,45",
    "w": "3,47 8,78 15,98! 26,62! 33,98! 46,72 52,45",
    "x": "4,47 20,74 40,99 | 38,46 20,74 1,100",
    "y": "5,47 7,72 17,90 30,80 40,48! 38,90 28,124 8,132 -1,121",
    "z": "4,50 20,49 36,47! 20,72 4,97! 22,97 43,95",
    "A": "36,0 20,52 1,101 | 34,1 46,52 60,100 | 10,66 32,65 56,62",
    "B": "10,2 8,50 7,99 | 3,6 30,0 45,13 40,34 11,48! 42,48 54,68 44,92 3,99",
    "C": "55,16 42,1 21,6 6,34 6,68 20,96 41,99 58,86",
    "D": "11,2 9,50 8,98 | 1,6 32,1 56,20 61,54 48,86 25,99 2,98",
    "E": "46,5 24,1 9,14 14,38 34,46! 12,54 5,78 18,98 48,92",
    "F": "10,4 9,50 6,101 | 2,6 26,4 50,0 | 9,50 24,49 40,46",
    "G": "55,17 42,1 21,6 6,34 6,68 20,96 40,97 54,80 55,58! 36,60 | 55,58 56,84 54,104",
    "H": "9,1 8,50 6,100 | 53,0 51,50 52,100 | 7,52 30,51 52,47",
    "I": "9,1 8,50 7,100 // 10,0 8,50 8,100",
    "J": "36,0 37,60 29,94 14,99 1,86",
    "K": "9,1 8,50 6,100 | 50,1 30,34 8,58 | 20,48 36,74 58,100",
    "L": "10,0 8,50 8,97! 28,98 48,93",
    "M": "12,2 9,50 2,100 | 12,3 26,40 38,74! 52,38 66,2! 69,50 75,100",
    "N": "8,101 9,50 9,2! 30,50 52,98! 54,50 56,0",
    "O": "32,1 12,14 4,50 13,88 32,99 52,86 60,48 50,12 28,2",
    "P": "10,2 9,50 6,101 | 2,6 32,0 50,15 47,40 30,54 8,56",
    "Q": "32,1 12,14 4,50 13,88 32,99 52,86 60,48 50,12 28,2 | 36,74 48,90 66,102",
    "R": "10,2 9,50 6,101 | 2,6 32,0 49,14 45,38 28,50 8,53! 34,70 58,100",
    "S": "48,14 34,1 15,6 8,23 18,42 38,54 49,72 42,93 22,100 2,88",
    "T": "0,5 28,4 58,1 | 30,4 28,50 27,101",
    "U": "7,1 5,50 10,84 26,99 43,88 51,50 52,0",
    "V": "2,0 16,50 28,99! 42,50 56,0",
    "W": "2,0 10,50 19,98! 38,30! 52,98! 66,50 74,0",
    "X": "4,1 28,48 54,100 | 52,0 28,50 1,100",
    "Y": "2,0 14,30 28,50 | 54,0 38,40 14,101",
    "Z": "4,4 28,4 52,2! 28,50 3,97! 30,98 56,94",
    "0": "27,1 10,14 4,50 11,87 27,99 43,86 49,48 41,12 24,2",
    "1": "2,24 12,15 20,1! 18,50 18,100",
    "2": "5,22 14,4 32,1 45,16 40,40 22,68 3,97! 26,97 50,93",
    "3": "5,13 20,1 38,5 43,22 32,42 17,47! 40,51 49,70 40,92 20,100 1,88",
    "4": "30,1 16,38 2,66! 28,66 54,62 | 40,34 38,70 37,101",
    "5": "48,2 30,4 12,5! 10,24 8,44! 30,38 47,54 45,82 26,99 2,91",
    "6": "42,2 22,18 7,52 6,80 20,99 38,94 47,74 37,56 20,58 7,74",
    "7": "2,5 26,4 50,2! 34,46 19,101 | 12,52 26,50 42,47",
    "8": "44,14 28,0 9,10 13,32 32,49 47,70 41,94 21,99 5,85 10,63 30,46 43,30 44,14",
    "9": "45,28 32,47 13,45 4,26 13,5 32,2 45,20 46,50 38,80 26,101",
    ".": "6,95 9,97 .",
    ",": "9,94 9,106 1,118",
    ":": "8,55 11,57 . | 6,95 9,97 .",
    ";": "9,55 12,57 . | 9,94 9,106 1,118",
    "!": "13,0 10,38 7,70 | 5,95 8,97 .",
    "?": "3,18 15,2 34,2 44,17 37,36 21,50 19,70 | 16,95 19,97 .",
    "'": "9,1 8,12 4,24",
    '"': "9,1 8,12 5,23 | 23,0 22,12 19,23",
    "-": "2,66 16,65 32,63",
    "/": "38,-5 20,50 1,106",
    "%": "18,4 6,14 6,34 17,41 28,32 28,13 16,5 | 60,2 38,48 14,100 | 61,60 48,69 47,89 59,98 71,88 71,69 59,61",
    "&": "64,98 40,68 18,31 20,7 35,1 45,14 36,35 12,59 5,82 19,99 39,94 59,58",
    "(": "24,-6 9,20 4,52 10,86 25,108",
    ")": "3,-6 18,20 23,52 17,86 1,108",
    "+": "3,60 24,59 46,56 | 25,36 24,58 24,82",
    "#": "24,12 18,50 11,92 | 48,10 42,50 35,90 | 3,40 28,39 56,36 | 1,68 26,67 53,64",
}
FAMILY = {"’": "'", "‘": "'", "“": '"', "”": '"', "–": "-", "—": "-", "…": "...", "\u00a0": " "}

# w: thickness of the brush as a part of the height. flat, angle: the brush is not round. gap: the white between two letters. word: between two words
HANDS = {
    "sign": dict(w=.190, flat=.74, angle=-22., gap=17., near=7.5, word=40., slant=0., lively=1., lift=.10, dry=1, soft=6.),
    "note": dict(w=.096, flat=.60, angle=-38., gap=13., near=6.5, word=37., slant=8., lively=1.25, lift=.34, dry=0, soft=3.),
    "title": dict(w=.260, flat=.62, angle=-12., gap=17., near=10., word=36., slant=0., lively=2.1, lift=-.16, dry=0, soft=6., waist=.15, wide=1.27, rough=.25, free=.45),
}


def _glyph_strokes(hand, ch):
    """The strokes of a letter as [(points, corner, is it a dab)], one list for each form of the letter."""
    book = (NOTE,) if hand == "note" else (SIGN, LOW)
    text = next((b[ch] for b in book if ch in b), None)
    if text is None:
        raise KeyError(f"letters.py has no {ch!r}. There are A-Z a-z 0-9 . , : ; ! ? ' \" - / % & ( ) + #")
    out = []
    for form in text.split("//"):
        strokes = []
        for s in form.split("|"):
            dab = s.strip().endswith(".")
            v = pen.shape(" ".join(s.replace(" .", "").split()))
            strokes.append((v.p.copy(), v.corner.copy(), dab))
        out.append(strokes)
    return out


# ------------------------------------------------------------------ the brush
def _area(t):
    return (t[:, 1, 0] - t[:, 0, 0]) * (t[:, 2, 1] - t[:, 0, 1]) - (t[:, 2, 0] - t[:, 0, 0]) * (t[:, 1, 1] - t[:, 0, 1])


def _add(path, tri, hole=False):
    """Triangles into a path, all turned the same way round, so that they only ever add up. A hole turns the other way."""
    a = _area(tri)
    tri = np.where((a < 0)[:, None, None] != hole, tri[:, ::-1], tri)[np.abs(a) > 1e-6]
    for t in tri.tolist():
        path.addPoly([tuple(q) for q in t], True)


def _strip(path, a, b, hole=False):
    """The band between two edges. In one piece where it lies flat; triangle by triangle where a tight bend folds it over itself."""
    t = np.stack([np.stack([a[:-1], a[1:], b[:-1]], 1), np.stack([b[:-1], a[1:], b[1:]], 1)])
    k = _area(t.reshape(-1, 3, 2)).reshape(2, -1)
    way = 1. if k.sum() >= 0 else -1.
    flat = (k * way > 0).all(0)
    if (~flat).any():
        _add(path, t[:, ~flat].reshape(-1, 3, 2), hole)
    e = np.flatnonzero(np.diff(np.r_[0, flat.astype(int), 0]))
    for i, j in zip(e[::2], e[1::2]):
        q = np.vstack([a[i:j + 1], b[i:j + 1][::-1]])
        path.addPoly([tuple(v) for v in (q if (way > 0) != hole else q[::-1]).tolist()], True)


def dab(path, x, y, r, seed=0):
    """A full stop: the brush is pressed down once. Added to a path."""
    t = np.arange(18) * math.pi / 9
    q = seed * 1.7
    m = r * (1 + .09 * np.cos(2 * t + q) + .07 * np.cos(3 * t + 2 * q) + .02 * noise(t * 5 + q, 2))
    a, (x, y) = math.radians(-20 + 12 * float(noise(q, 1))), (x, y)
    u, v = m * 1.08 * np.cos(t), m * .93 * np.sin(t)
    p = np.stack([x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a)], 1)
    _add(path, np.stack([np.broadcast_to((x, y), p.shape), p, np.roll(p, -1, 0)], 1))
    return p


def brush(path, p, w, seed=0, flat=.74, angle=-22., lift=.10, dry=0, start=True, end=True, waist=.05, rough=1.):
    """One stroke of a flat brush along the points p, added to a skia path. It lands, is pulled, and lifts; it is wider across its edge than along it.
    lift: how much thinner it is where it leaves the paper (below 0: it is pressed). waist: how much thinner in the middle. dry: the hairs may part at
    the end. start, end: is this where it lands and where it lifts?"""
    u, x, y, nx, ny = pen._even(p, max(w * .17, .9))
    L, q = max(u[-1], 1e-6), seed * 5.17 + 1.3
    e = math.radians(angle)
    ex, ey = math.cos(e), math.sin(e)
    r = .5 * w * np.sqrt((nx * ex + ny * ey) ** 2 + (flat * (ny * ex - nx * ey)) ** 2)
    r = .30 * .5 * w * (1 + flat) / 2 + .74 * r                                  # the hand turns the brush a little, so no side becomes a hair
    r = r * (1 + .10 * noise(u / (w * 3.1) + q, 0) + .035 * noise(u / (w * .8) + q * 1.9, 1))
    r = r * (1 + (.10 * np.exp(-(u / (w * .8)) ** 2) if start else 0) - waist * np.sin(np.pi * u / L))
    if end:
        r = r * (1 - lift * np.clip(1 - (L - u) / min(w * 5, L * .75), 0, 1) ** 1.7)
    if start and lift > .2:
        r = r * (1 - .5 * lift * np.clip(1 - u / min(w * 2.6, L * .5), 0, 1) ** 1.5)
    l = r * (1 + .05 * rough * noise(u / (w * .42) + q * 2.3, 2)) + .010 * rough * w * noise(u / (w * .11) + q, 3)
    m = r * (1 + .05 * rough * noise(u / (w * .47) + q * 3.1, 3)) + .010 * rough * w * noise(u / (w * .13) + q * 1.4, 1)
    a, b = np.stack([x + nx * l, y + ny * l], 1), np.stack([x - nx * m, y - ny * m], 1)
    _strip(path, a, b)
    t = np.linspace(-1, 1, 11) * math.pi / 2
    for i, sign, real in ((0, -1, start), (-1, 1, end)):                         # the ends: a slanted, slightly rounded edge, as a flat brush leaves it
        n, k = np.array((nx[i], ny[i])), sign * np.array((-ny[i], nx[i]))        # across the stroke, and out of it
        slant = np.clip((ex * k[0] + ey * k[1]) * np.sign(ex * n[0] + ey * n[1] + 1e-9), -.6, .6) * (.55 if real else .2)
        far = .5 * w * ((.36 if real else .55) + .10 * noise(q * 3 + i, 1))
        s = np.sign(np.sin(t)) * np.abs(np.sin(t)) ** .62
        o = np.cos(t) ** .55 * far + slant * r[i] * s
        rim = np.array((x[i], y[i])) + n * (np.where(s > 0, l[i], m[i]) * s)[:, None] + k * o[:, None]
        rim = np.vstack([(x[i], y[i]) - n * m[i], rim, (x[i], y[i]) + n * l[i]])
        mid = np.broadcast_to(np.array((x[i], y[i])) - k * .12 * w, (len(rim) - 1, 2))
        _add(path, np.stack([mid, rim[:-1], rim[1:]], 1))
        if dry and sign > 0 and real and L > 2.4 * w and rnd(seed, 7) < .30:     # now and then the hairs part where the brush runs dry
            for j in range(1 + int(rnd(seed, 8) * 2)):
                side, deep = (rnd(seed, j, 1) - .5) * 1.5, w * (.5 + 1.1 * rnd(seed, j, 2))
                g = np.flatnonzero(u > L - deep)
                if len(g) < 4:
                    continue
                v = np.linspace(0, 1, len(g))
                h = w * (.020 + .035 * rnd(seed, j, 3)) * v ** 1.3 * (1 + .9 * noise(v * 5 + j + q, 2))
                c0 = np.stack([x[g], y[g]], 1) + np.stack([nx[g], ny[g]], 1) * (side * r[g])[:, None]
                c0 = np.vstack([c0, c0[-1] + k * far * 1.3])
                h, nn = np.r_[h, h[-1]], np.vstack([np.stack([nx[g], ny[g]], 1), n])
                f, d = c0 + nn * h[:, None], c0 - nn * h[:, None]
                _strip(path, f, d, True)
    return np.vstack([a, b])


def arm(line, soft):
    """The line as an arm pulls it: evenly spaced, small kinks gone, both ends where they were."""
    u, x, y, _, _ = pen._even(line, 1.5)
    if len(u) < 8 or not soft:
        return line
    n = int(3 * soft / 1.5) + 1
    k = np.exp(-.5 * (np.arange(-n, n + 1) * 1.5 / soft) ** 2)
    out = []
    for v in (x, y):
        v = np.r_[2 * v[0] - v[n:0:-1] if len(v) > n else np.full(n, v[0]), v, 2 * v[-1] - v[-2:-n - 2:-1] if len(v) > n else np.full(n, v[-1])]
        out.append(np.convolve(v, k / k.sum(), "valid"))
    return np.stack(out, 1)


BANDS = np.linspace(-108, 36, 25)                                                # the heights at which the white between letters is measured


@lru_cache(4000)
def _letter(hand, ch, form, weight):
    """One letter, 100 high, base line at 0: (path, its left edge and its right edge at every height). form 0, 1, 2: the three variants."""
    H = HANDS[hand]
    w, forms = weight * 100, _glyph_strokes(hand, ch)
    strokes, k = forms[form % len(forms)], ord(ch)
    free = 0 if form < len(forms) and ch not in ".:;" else H.get("free", 1.)     # the first of each form is the one that was drawn
    turn = lambda *a: rnd(k, form, *a) - .5
    wide, lean = H.get("wide", 1.) * (1 + .09 * turn(1) * free), H["slant"] / 100 + .07 * turn(2) * free
    path, ink = sk.Path(), []
    for i, (p, corner, stop) in enumerate(strokes):
        p = p.copy()
        if free:
            p += [[turn(i, j, 3) * 5.4, turn(i, j, 4) * 5.0] for j in range(len(p))]
            p += (turn(i, 5) * 3, turn(i, 6) * 4)
        p[:, 1] = (w / 2 + (100 - w) * p[:, 1] / 100) - 100                       # the weight stays inside the height
        p[:, 0] = p[:, 0] * wide - p[:, 1] * lean
        seed = (k * 7 + form * 131 + i * 17) % 9973
        if stop:
            ink.append(dab(path, *p.mean(0), w * (.60 if hand != "note" else .78), seed))
            continue
        cuts = [0, *[j for j in np.flatnonzero(corner) if 0 < j < len(p) - 1], len(p) - 1]
        for j, (s, e) in enumerate(zip(cuts, cuts[1:])):
            line = pen.smooth(p[s:e + 1], np.zeros(e + 1 - s, bool), False)
            if len(line) == 2:
                line = line[0] + (line[1] - line[0]) * np.linspace(0, 1, 9)[:, None]
            line = arm(line, H["soft"])
            ink.append(brush(path, line, w, seed + j, H["flat"], H["angle"], H["lift"], H["dry"], j == 0, j == len(cuts) - 2, H.get("waist", .05), H.get("rough", 1.)))
    q = np.vstack(ink)
    n = np.clip(np.digitize(q[:, 1], BANDS) - 1, 0, len(BANDS) - 2)
    left, right = np.full(len(BANDS) - 1, np.inf), np.full(len(BANDS) - 1, -np.inf)
    np.minimum.at(left, n, q[:, 0])
    np.maximum.at(right, n, q[:, 0])
    return path, left, right


def _gap(a, b, want, near, deep=21.):
    """How far the origin of letter b lies behind that of letter a, so that the white between them is as much as elsewhere."""
    r, l = a[2], b[1]
    seen = np.isfinite(r) & np.isfinite(l)
    zone = np.isfinite(r) | np.isfinite(l)
    zone &= (BANDS[:-1] < 0)
    R, L = np.maximum(r, r[np.isfinite(r)].max() - deep), np.minimum(l, l[np.isfinite(l)].min() + deep)      # white counts only as deep as this
    d = want - float(np.mean((L - R)[zone])) if zone.any() else want - float(L.min() - R.max())
    if seen.any():
        d = max(d, near - float((l - r)[seen].min()))
    s = np.isfinite(r[:-1]) & np.isfinite(l[1:]), np.isfinite(r[1:]) & np.isfinite(l[:-1])               # and not too near from one height to the next
    for m, (x, y) in zip(s, ((r[:-1], l[1:]), (r[1:], l[:-1]))):
        if m.any():
            d = max(d, near * .8 - float((y - x)[m].min()))
    return d


@lru_cache(4000)
def _sized(hand, ch, form, weight, size):
    """_letter() at this size (small capitals are smaller), and how far it reaches to the left and to the right."""
    g = _letter(hand, ch, form, weight)
    if size != 1.:
        keep = np.interp(BANDS[:-1] / size, BANDS[:-1], np.arange(len(BANDS) - 1)).round().astype(int)
        g = g[0], g[1][keep] * size, g[2][keep] * size
        top = BANDS[:-1] < -100 * size - 4
        g[1][top], g[2][top] = np.inf, -np.inf
    return (*g, float(g[1][np.isfinite(g[1])].min()), float(g[2][np.isfinite(g[2])].max()))


@lru_cache(30000)
def _apart(hand, a, b, want, near, deep):
    """_gap() for two letters by name. A long text asks for the same few hundred pairs many thousand times until its lines are broken."""
    return _gap(_sized(hand, *a), _sized(hand, *b), want, near, deep)


@lru_cache(8000)
def _places(text, hand, weight, seed, spread, small):
    """Where the letters of a line stand, 100 high: [(letter, its number, x)], and how wide the line is. This only measures."""
    H, out, x, last, seen, edge = HANDS[hand], [], 0., None, {}, 0.
    k, low, before = weight / H["w"], 0, ""
    for i, ch in enumerate(text):
        if ch == " ":
            low += 1
            continue
        size = 1.
        if small and ch.islower():
            ch, size = ch.upper(), small
        form = (seen.get(ch, 0) + seed) % 3
        seen[ch] = seen.get(ch, 0) + 1
        g = ch, form, round(weight * (.45 + .55 / size), 3), size
        *_, left, right = _sized(hand, *g)
        if last is None:
            x = -left
        elif low:                                                                # a new word begins behind the last edge of the old one
            x = edge + low * H["word"] * (.6 + .4 * spread) * (size if small else 1) - left
        else:
            stop = ch in ".,:;!?'\"-" or before in "'\"-"
            x += _apart(hand, last, g, H["gap"] * spread * (.55 + .45 * k), H["near"] * min(spread, 1.) * (1.5 if stop else 1), 9. if stop else 21.)
        edge = max(edge, x + right)
        low, last, before = 0, g, ch
        out.append((g, i, x))
    return out, edge


@lru_cache(1000)
def _line(text, hand, weight, seed, spread, small):
    """The same line to paint: [(path of a letter, matrix, x, how far it reaches to the right)], and its width."""
    places, wide = _places(text, hand, weight, seed, spread, small)
    out, live = [], HANDS[hand]["lively"]
    for g, i, x in places:
        q, size = seed * 3.7 + i, g[3]
        dy = live * (2.1 * float(noise(q * .37, 0)) + 1.5 * float(noise(q * .91 + 40, 1)))
        m = sk.Matrix()
        m.setScale(size * (1 + .030 * live * float(noise(q * .8 + 9, 2))), size * (1 + .034 * live * float(noise(q * .7 + 70, 3))))
        m.postRotate(live * 1.7 * float(noise(q * .77 + 20, 2)))
        m.postTranslate(x, dy)
        path, *_, right = _sized(hand, *g)
        out.append((path, m, x, right))
    return out, wide


def _weight(hand, w, h):
    return round(HANDS[hand]["w"] if w is None else w / h, 3)


def _clean(text):
    for a, b in FAMILY.items():
        text = text.replace(a, b)
    return text


def line_path(text, h, hand="sign", w=None, seed=0, spread=1., small=0):
    """The words as one skia path that begins at (0, 0) on the base line, and their width. For clipping, burning in, or painting in your own way."""
    out, wide = _line(_clean(text), hand, _weight(hand, w, h), int(seed), float(spread), float(small))
    path, s = sk.Path(), sk.Matrix()
    s.setScale(h / 100, h / 100)
    for g, m, *_ in out:
        path.addPath(g, sk.Matrix.Concat(s, m))
    return path, wide * h / 100


def width(text, h, hand="sign", w=None, seed=0, spread=1., small=0):
    """How wide write() will be."""
    return _places(_clean(text), hand, _weight(hand, w, h), int(seed), float(spread), float(small))[1] * h / 100


def write(c, text, x, y, h, color="ink", w=None, seed=0, align="left", spread=1., hand="sign", small=0, a=1.):
    """One line of words on the base line at (x, y), capitals h high. w: thickness of the brush. align: left, center, right. small=.8: small letters are
    painted as capitals of .8 of the height. Returns the width."""
    path, wide = line_path(text, h, hand, w, seed, spread, small)
    m = sk.Matrix()
    m.setTranslate(x - wide * dict(left=0., center=.5, right=1.)[align], y)
    path.transform(m)
    wash(c, path, color, a)
    return wide


# ------------------------------------------------------------------ many words
def lines_of(text, h, wide, hand="sign", even=False, **how):
    """Words broken into lines no wider than `wide`. "\\n" always breaks. even=True: all lines about as long, as on a sign."""
    out = []
    for part in _clean(text).split("\n"):
        words, now = part.split(), []
        rows = []
        for v in words:
            if now and width(" ".join(now + [v]), h, hand, **how) > wide:
                rows.append(" ".join(now))
                now = []
            now.append(v)
        rows.append(" ".join(now))
        if even and 1 < len(rows) < 5 and len(words) < 14:
            from itertools import combinations
            best = None
            for cut in combinations(range(1, len(words)), len(rows) - 1):
                v = [" ".join(words[i:j]) for i, j in zip((0, *cut), (*cut, len(words)))]
                size = [width(q, h, hand, **how) for q in v]
                if max(size) <= wide and (best is None or max(size) < best[0]):
                    best = max(size), v
            rows = best[1] if best else rows
        out += rows
    return out


def fit(text, wide, high, lines=2, hand="sign", lead=1.22, most=1e9, **how):
    """The largest height of the capitals at which the words fill a box, on at most so many lines: (h, [lines])."""
    text, best = _clean(text), (0., [text])
    for n in range(1, lines + 1):
        lo, hi = 1., min(most, high / (1 + (n - 1) * lead))
        for _ in range(9):
            h = (lo + hi) / 2
            rows = lines_of(text, h, wide, hand, True, **how)
            if len(rows) <= n and all(width(r, h, hand, **how) <= wide for r in rows):
                lo = h
            else:
                hi = h
        rows = lines_of(text, lo, wide, hand, True, **how)
        if lo > best[0] and len(rows) <= n:
            best = lo, rows
    return best


def block(c, text, x, y, h, wide, lead=1.35, color="ink", w=None, seed=0, align="left", spread=1., hand="note", a=1., even=False, small=0):
    """Many words, broken into lines no wider than `wide`. y: the base line of the first one, lead: from line to line in heights. The left edge wanders a
    little, as when somebody writes by hand. Returns the base line of the last line."""
    how = dict(w=w, spread=spread, small=small)
    for i, row in enumerate(lines_of(text, h, wide, hand, even, **how)):
        if i:
            y += h * lead * (1 + .035 * (rnd(seed, i, 5) - .5))
        dx = (rnd(seed, i, 6) - .5) * h * .22 if align == "left" else 0
        with pen.at(c, x + dx, y, 1, (rnd(seed, i, 7) - .55) * (.9 if hand == "note" else .5)):
            write(c, row, 0, 0, h, color, w, seed + 5 * i, align, spread, hand, small, a)
    return y


# ------------------------------------------------------------------ the title
def _even_ring(q, step):
    q = np.vstack([q, q[:1]])
    d = np.hypot(*np.diff(q, axis=0).T)
    s = np.r_[0, np.cumsum(d)]
    n = max(int(s[-1] / step), 8)
    u = np.arange(n) * s[-1] / n
    return np.stack([np.interp(u, s, q[:, 0]), np.interp(u, s, q[:, 1])], 1), s[-1] / n


def ring_lines(q, step, near, sharp=38.):
    """A closed outline cut where it turns sharply: (evenly spaced points, numbers of the corners)."""
    q, d = _even_ring(q, step)
    k = max(2, int(near / d))
    a, b = q - np.roll(q, k, 0), np.roll(q, -k, 0) - q
    turn = np.degrees(np.abs((np.arctan2(b[:, 1], b[:, 0]) - np.arctan2(a[:, 1], a[:, 0]) + math.pi) % (2 * math.pi) - math.pi))
    n, out = len(q), []
    for i in np.argsort(-turn):
        if turn[i] < sharp:
            break
        if all(min((i - j) % n, (j - i) % n) > k * 1.4 for j in out):
            out.append(int(i))
    return q, sorted(out)


def _contour(c, q, corners, w, color, seed, light=.45, hole=False):
    """An outline pulled in strokes from corner to corner, thick on the side away from the light, thin and sometimes gone in the light."""
    from . import style
    n = len(q)
    area = .5 * float(np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]))
    t = np.roll(q, -2, 0) - np.roll(q, 2, 0)
    t /= np.hypot(*t.T)[:, None] + 1e-9
    out = np.stack([t[:, 1], -t[:, 0]], 1) * (1 if (area > 0) != hole else -1)
    w = min(w, .13 * float(np.ptp(q, 0).min()))
    dark = .5 - .5 * (out @ np.array(style.LIGHT))
    cuts = corners or [0, n // 2]
    path = sk.Path()
    for j, a in enumerate(cuts):
        b = cuts[(j + 1) % len(cuts)]
        i = np.arange(a - 1, (b if b > a else b + n) + 2) % n
        if len(i) < 5:
            continue
        p, k = q[i], np.convolve(np.pad(dark[i], 4, "edge"), np.ones(9) / 9, "valid")
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
        m = np.stack([np.gradient(p[:, 1]), -np.gradient(p[:, 0])], 1)
        m /= np.hypot(*m.T)[:, None] + 1e-9
        z = seed * 3.1 + j * 7.7
        r = .5 * w * (light + (1.25 - light) * k) * (1 + .22 * noise(s / (w * 9) + z, 0) + .08 * noise(s / (w * 2) + z, 1))
        r *= np.clip(np.minimum(s, s[-1] - s) / (w * 1.5) + .45, 0, 1)
        g = p + m * (w * .16 * noise(s / (w * 7) + z, 2))[:, None]
        l, o = g + m * r[:, None], g - m * r[:, None]
        _strip(path, l, o)
        for e in (0, -1):
            dab(path, *g[e], float(r[e]) * .98, seed + j)
    c.drawPath(path, pen.solid(color))


def _is_hole(face, q):
    """Is the inside of this ring empty?"""
    b = np.roll(q, -1, 0)
    i = int(np.argmax(np.hypot(*(b - q).T)))
    t, p = b[i] - q[i], (q[i] + b[i]) / 2
    n = np.array((t[1], -t[0])) / (np.hypot(*t) + 1e-9)
    area = float(np.sum(q[:, 0] * b[:, 1] - b[:, 0] * q[:, 1]))
    p = p + n * (1. if area > 0 else -1.)                                         # a little outside the ring
    return face.contains(float(p[0]), float(p[1]))


def _walls(face, rings, d):
    """The drop side of a flat shape: its walls that can be seen, from the back to the front, as [(from, to, does it look down?)]."""
    out = []
    for q in rings:
        b = np.roll(q, -1, 0)
        t = b - q
        n = np.stack([t[:, 1], -t[:, 0]], 1) / (np.hypot(*t.T)[:, None] + 1e-9)
        i = int(np.argmax(np.hypot(*t.T)))
        p = (q[i] + b[i]) / 2 + n[i] * .8
        if face.contains(float(p[0]), float(p[1])):                               # out of the letter, never into it
            n = -n
        n = (n + np.roll(n, 1, 0) + np.roll(n, -1, 0)) / 3
        out += [(float((q[j] + b[j]) @ d), q[j], b[j], n[j, 1] > .9 * n[j, 0]) for j in np.flatnonzero(n @ d > 0)]
    return sorted(out, key=lambda v: v[0])


def _hidden(p, d, rings, far=1.):
    """Is this point of the drop side covered by a wall or a face that lies nearer to us? It looks back along the way the letter was dropped."""
    for q in rings:
        a, e = q, np.roll(q, -1, 0) - q
        det = -d[0] * e[:, 1] + d[1] * e[:, 0]
        det = np.where(np.abs(det) < 1e-9, 1e-9, det)
        v = a - p
        s, u = (v[:, 0] * -e[:, 1] + v[:, 1] * e[:, 0]) / -det, (-d[0] * v[:, 1] + d[1] * v[:, 0]) / -det
        hit = (s > .04) & (s < far) & (u >= 0) & (u <= 1)
        if hit.any():
            return True
    return False


def _cut_out(path, step=2.4, shut=3.6, open_=2.5):
    """The outlines of strokes that lie over each other, as if cut out with one pair of scissors: nicks are filled, crumbs are gone. -> rings"""
    import cv2
    b, z = path.getBounds(), 3.
    x, y = b.left() - 12, b.top() - 12
    f = sk.Surface.MakeRasterN32Premul(int((b.width() + 24) * z), int((b.height() + 24) * z))
    g = f.getCanvas()
    g.scale(z, z)
    g.translate(-x, -y)
    g.drawPath(path, sk.Paint(AntiAlias=True, Color=0xffffffff))
    m = f.makeImageSnapshot().toarray()[..., 3]
    for how, r in ((cv2.MORPH_CLOSE, shut), (cv2.MORPH_OPEN, open_)):
        n = 2 * int(r * z / 2) + 1
        m = cv2.morphologyEx(m, how, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n)))
    out = []
    for q in cv2.findContours((m > 127).astype("u1"), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)[0]:
        q = q[:, 0].astype(float) / z + (x, y)
        if abs(np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1])) < 70:
            continue
        k = np.exp(-.5 * (np.arange(-12, 13) / 4.5) ** 2)
        q = np.stack([np.convolve(np.r_[v[-12:], v, v[:12]], k / k.sum(), "valid") for v in q.T], 1)
        out.append(_even_ring(q, step)[0])
    return out


def title_width(text, h, drop=(.12, .15), w=None, small=.76, spread=1., seed=0):
    """How wide title() will be."""
    return (_line(_clean(text), "title", _weight("title", w, h), int(seed), float(spread) * (1 + drop[0]), float(small))[1] + 100 * drop[0]) * h / 100


def _title_letter(c, path, x, y, k, d, color, side, dark, line, seed):
    rings = _cut_out(path)
    face = sk.Path()
    for q in rings:
        face.addPoly([tuple(v) for v in q.tolist()], True)
    face.setFillType(sk.PathFillType.kEvenOdd)
    whole, runs = sk.Path(), []
    for _, a, b, low in _walls(face, rings, d):
        if not runs or runs[-1][0] != low:
            runs.append((low, sk.Path()))
        t = np.array([[a, b, a + d], [a + d, b, b + d]])
        _add(runs[-1][1], t)
        _add(whole, t)
    whole.addPath(path)
    with pen.at(c, x, y, k):
        for low, p in runs:
            wash(c, p, dark if low else side)
        wash(c, face, color)
        pen.shadow(c, face, pen.tone(color, -.8), 5.5, 3)
        cut = [ring_lines(q, 2.2, 9.) for q in rings]
        with pen.inside(c, face):                                                 # a dry brush leaves some light on the side of the lamp
            for j, (q, _) in enumerate(cut):
                _shine(c, q, pen.tone(color, 1), seed + 40 * j, face)
        for j, q in enumerate(_cut_out(whole, 2.2, 1.5, 1.)):
            q, corners = ring_lines(q, 2.2, 9.)
            _contour(c, q, corners, 5.2, line, seed + 11 * j, .50)
        for j, (q, corners) in enumerate(cut):
            for i in corners:
                p = q[i]
                if not any(face.contains(*map(float, p + d * t)) or _hidden(p + d * t, d, rings, t - .08) for t in (.2, .5, .75, .97)):
                    pen.ink(c, np.array([p + d * .04, p + d * .5, p + d * 1.02]), 4.2, line, seed + i, (.3, .5), 1., 0)
            _contour(c, q, corners, 3.7, line, seed + 5 * j, .40, _is_hole(face, q))


def _shine(c, q, color, seed, face):
    """Two or three light strokes along the edge that looks to the light."""
    from . import style
    n = len(q)
    t = np.roll(q, -3, 0) - np.roll(q, 3, 0)
    m = np.stack([t[:, 1], -t[:, 0]], 1) / (np.hypot(*t.T)[:, None] + 1e-9)
    i = int(np.argmin(q[:, 0]))
    if face.contains(*map(float, q[i] + m[i] * 2)):
        m = -m
    lit = m @ np.array(style.LIGHT) > .62
    i = int(np.argmin(lit))
    lit, order = np.roll(lit, -i), np.roll(np.arange(n), -i)
    edge = np.flatnonzero(np.diff(np.r_[0, lit.astype(int), 0]))
    for a, b in zip(edge[::2], edge[1::2]):
        long = b - a
        if long < 9:
            continue
        g = order[a + int(long * (.10 + .2 * rnd(seed, a))):b - int(long * (.12 + .35 * rnd(seed, b)))]
        if len(g) > 5:
            pen.ink(c, q[g] - m[g] * 6.5, 3.4, color, seed + int(a), (.8, 1.2), .9, 0)


def title(c, text, x, y, h, color="lamp", side="accent", line="ink", align="left", seed=0, drop=(.12, .15), arch=0., w=None, small=.76, spread=1.):
    """Theatrical letters with a drop side, as before a cartoon of 1950. (x, y): the base line, h: height of the large letters; small letters become
    smaller capitals. side: colour of the drop side, drop: how far it goes right and down (in heights). arch: how far the middle of the row rises
    (in heights). It paints from the last letter to the first, so that no drop side lies on its neighbour. Returns the width."""
    out = _line(_clean(text), "title", _weight("title", w, h), int(seed), float(spread) * (1 + drop[0]), float(small))[0]
    wide = title_width(text, 100, drop, w and w * 100 / h, small, spread, seed)
    k, x = h / 100, x - wide * h / 100 * dict(left=0., center=.5, right=1.)[align]
    d, dark = 100 * np.array(drop), pen.tone(side, -1)
    for i in range(len(out) - 1, -1, -1):
        g, m, at_x, far = out[i]
        u = 2 * (at_x + far / 2) / wide - 1
        turn = sk.Matrix()
        turn.setTranslate(-at_x, 0)
        turn.postRotate(math.degrees(math.atan2(4 * arch * 100 * u, wide)))
        turn.postTranslate(at_x, -100 * arch * (1 - u * u))
        q = sk.Path(g)
        q.transform(sk.Matrix.Concat(turn, m))
        _title_letter(c, q, x, y, k, d, color, side, dark, line, seed * 31 + i)
    return wide * k
