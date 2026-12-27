"""ladies.py: a lady with her hair pinned up, as an example of a woman's head on this construction. Three-quarter view, looking left; units of parts.py.

    head(c, P, look, open, mouth, brow, sway)      the head alone, for a posed body: with b.head(c): ladies.head(c, P)
    draw(c, light, ...)                            a portrait, with the bare neck of throat.py and the neckline of her gown
    P = Pal(LADY, light)                           her colours; a new person is a new list of numbers and colours, never a new construction

She has nobody's face: these are the middle numbers of face34.WOMAN. The hair is made as up.py says: one mass, wedges of shadow along the comb, a broken shine, a few loose strands."""
from parts import *
from face34 import face34, axis, WOMAN
import throat, up, wear

LADY = dict(skin=['#f6e0d2', '#d8a798', '#a86c68', '#5a2b30'], lip=['#c25a60', '#8d3646', '#5a1c2e', '#48142a'], lid=['#d8a094', '#ad716a', '#7c4850'], hair=['#7a4a35', '#4e2c28', '#321b1e', '#1c0f14'], shine=['#c98f62'], lash=['#24121a', '#24121a', '#24121a'],
            eye=['#5f8a86'], eyelight=['#a9cbbf'], eyedark=['#2f5054'], eyerim=['#1a2c30'], eyepupil=['#0f1a1e'], eyewhite=['#f4eff2', '#bcaec4'], glint=['#ffffff'], pearl=['#f7f2ef', '#c0b0c2', '#8f7f9c', '#4b3a5a'], gold=['#e6c27a', '#a5733c', '#6b4527', '#392212'], gem=['#6fa3b8', '#44718a', '#2d4d63', '#182a3a'],
            dress=['#86a9a2', '#587a76', '#3d5858', '#213233'], lace=['#f6f0f2', '#b9abc6', '#8d7ea2', '#4b3a5a'], glove=['#f8f2ea', '#c6b4c4', '#95829f', '#4b3a5a'], shoe=['#efe3cf', '#c0a893', '#91765f', '#57422f'], stocking=['#f3e9e2', '#cdb6b2', '#a08a8c', '#5a4448'])
M = axis(dict(WOMAN), 'woman')
PIVOT = (28, 122)

# ---- her hair: a parting a little to the far side, two waves back over the temples to a knot high at the back
KNOT = "72,-70! 62,-92 70,-118 94,-132 124,-128 143,-106 146,-78 132,-54 108,-46 86,-54!"
CAP = "-80,24! -93,4 -98,-24 -90,-54 -66,-80 -28,-94 20,-97 66,-88 100,-62 116,-24 113,16 99,46! 86,40 72,28 58,20! 50,2 32,-12 6,-22 -30,-31! -50,-22 -64,-6 -74,18!"
NAPE = "58,-24! 98,-36 116,-8 113,30 102,54 92,72! 86,70 80,62! 74,44 68,26!"
K = dict(
    knot=dict(D=("152,-104! 138,-94 126,-82! 140,-80 126,-66 112,-58! 122,-48 106,-42 88,-46! 100,-30! 160,-40!",), W=(("74,-78 84,-104 108,-114 136,-104", 6.2), ("80,-62 98,-78 122,-82 142,-72", 6.0), ("92,-52 104,-58 118,-58", 3.4)),
              L=(("78,-90 90,-112 106,-122", .8, .06, .7), ("142,-90 130,-98 116,-100", .9, .06, .7), ("86,-56 100,-68 114,-70", .9, .06, .7)), S=(("88,-100 96,-108 106,-111", 3.4), ("96,-88 103,-92 110,-93", 2.2))),
    cap=dict(D=("132,-20! 112,-18 97,-10! 114,-6 99,2 82,8! 101,11 90,19 76,24! 90,29 82,38 74,42! 72,70! 138,66!", "-72,22! -75,6 -78,-10 -86,-40! -99,-30! -99,10!"),
             W=(("-8,-27 14,-50 48,-64 88,-62", 5.6), ("24,-14 48,-29 80,-35 113,-27", 7.4), ("54,8 72,0 92,-1 110,4", 4.2), ("-34,-29 -58,-30 -75,-42", 5.4, -1)),
             L=(("-10,-29 0,-51 20,-69", 1., .06, .7), ("8,-20 32,-40 64,-49", 1., .06, .7), ("14,-17 31,-30 49,-37", 1., .06, .7), ("40,-7 57,-14 75,-17", 1., .06, .7), ("113,-36 93,-42 73,-40", 1., .06, .7), ("119,24 107,11 91,9", 1., .06, .7), ("-29,-29 -49,-37 -64,-53", .9, .06, .7)),
             S=(("20,-53 31,-60 43,-64", 4.4), ("30,-42 42,-50 56,-54", 5.0), ("-46,-53 -52,-60 -55,-67", 3.2)),
             U=(("-6,-25 6,-18 21,-13", 3., -1), ("17,-15 30,-10 43,-4", 3.4, -1), ("40,-5 51,3 59,15", 3.2, -1))),
    temple="46,3! 61,9 72,21 74,37 69,55! 66,43 60,33 53,24!", near=(("61,11 72,36 64,62 71,92", 6.0), ("56,15 60,37 55,58", 2.8)), far=(("-77,10 -89,33 -85,57 -93,84", 5.0), ("-73,14 -80,31 -78,48", 2.4)), nape=(("90,58 103,86 96,116 105,146", 5.8), ("84,62 89,81 85,98", 2.6)))


def head(c, P, look=(-.6, -.1), open=.80, mouth='shut', brow=(-14, 4), sway=0, **k):                                             # brow: with the inner ends as the model has them she looks stern
    HL = P['hair_']; up.mass(c, KNOT, P, K['knot'])
    fill(c, NAPE, P['hair2'])
    for q_, w in K['nape']: up.strand(c, q_, w, P, None, sway, 'hair2', 'hair3')
    fill(c, "58,12! 70,18 84,36 82,58 72,56 64,42!", P['hair3']); fill(c, "42,0! 60,10 66,34 60,46! 44,38!", P['skin2'])                 # behind the ear hair, before it the temple in shadow: nothing of the room looks through
    face = face34(c, P, M, look, open, mouth, brow, fringe="-92,30! -73,20 -67,4 -54,-12 -32,-24! 2,-14 30,-4 49,10 56,24! 90,20! 60,-60! -90,-50!", **k)
    up.mass(c, CAP, P, K['cap'], w=0); up.underside(c, CAP, P, K['cap']['U']); cline(c, CAP, HL, W * .98, .0, .0, closed=True)
    pearls(c, line("64,-89 80,-80 95,-67 107,-48 111,-40", step=1.), 11, 3.4, P, 5, '#ffffff')                                   # a string of small pearls binds the knot
    fill(c, K['temple'], P['hair2']); cline(c, K['temple'], HL, W * .8, .0, .0, closed=True)
    for q_, w in (*K['far'], *K['near']): up.strand(c, q_, w, P, None, sway * .6, skin=P['skin2'], face=face)


def body(c, P, tilt=0, dx=0, dy=0):
    """The portrait's neck, shoulders and the neckline of her gown."""
    T = lambda x, y: turn((x, y), tilt, PIVOT, dx, dy); S, far, near = throat.body(T, [(-98, 258, 0), (-104, 330, 1), (-104, 430, 1), (206, 430, 1), (204, 300, 1), (190, 256, 0)]); fill(c, S, P['skin'])
    with inside(c, S): throat.shade(c, T, P['skin2'])
    cline(c, far + [(-98, 258, 0)], P['skin_'], None, .1, .1); cline(c, near + [(190, 256, 0)], P['skin_'], None, .1, .1); throat.lines(c, P['skin_']); wear.strung(c, throat.string(step=1.), P, 1., S)      # the pearls that she wears on a posed body, too
    D = "-84,236! -74,270 -52,300 -18,312 24,312 74,300 116,276 142,238! 168,234 194,252 208,286 212,330 208,430! -112,430! -114,340 -108,284 -98,250!"; fill(c, D, P['dress'])
    with inside(c, D): fill(c, "142,238! 134,280 116,312 104,350 112,430! 220,430! 220,240!", P['dress2']); [fill(c, q_, P['dress2']) for q_ in ("-40,310! -34,350 -36,392! -30,350!", "-6,314! 2,352 -2,396! 6,350!", "32,314! 42,352 36,396! 46,348!", "68,304! 76,344 68,386! 80,340!")]
    E = "-88,232! -78,266 -55,295 -18,306 24,306 73,294 113,271 140,234! 146,240! 119,278 76,303 25,315 -20,315 -58,303 -82,272 -93,240!"; fill(c, E, P['gold']); shade(c, E, "44,304! 73,294 113,271 140,234! 152,244! 120,284 78,306 44,316!", P['gold2']); cline(c, E, P['gold_'], .8, closed=True)
    cline(c, "-98,250 -108,284 -114,340 -112,430", P['dress_'], None, .1, .02); cline(c, "142,238 168,234 194,252 208,286 212,330 208,430", P['dress_'], None, .1, .02)


def draw(c, light='room', tilt=3, dx=12, dy=9, lean=-3, **k):
    P = Pal(LADY, light); dy += throat.DOWN                                                                                        # the head sits as deep on this neck as on a posed body
    with posed(c, lean, (30, 260)): body(c, P, tilt - lean, dx, dy)
    with posed(c, tilt, PIVOT, dx, dy): head(c, P, **k)
