"""mouths.py: the speaking mouths of the kit, drawn as a set.

Rules (research_notes/.../mouths_process.md and mouths_measured.md): the open mouth is drawn first, shut and half come out of it. The upper line and the upper teeth stay where they are, the lower lip
and the jaw do the work. Shut lies at the upper line. Inside: one flat muted red-brown, a thin row of teeth, the tongue on the lower jaw. Painted lips stay painted when the mouth opens.
u runs from the far corner (0) to the near one (1), v downward from the mouth line in thousandths of the head."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from parts import *

LINE = {'34': "0,0 .17,-4 .36,1.5 .52,1 .68,-3 .84,-4 1,1", 'front': "0,2 .16,-1 .34,-1.5 .44,1 .56,-1.5 .82,-2 1,0"}
#        the opening (corners with !), the lower edge of the teeth, the tongue (u, v, half width in units, half height as part of the opening), outer edge of the lower lip, outer edge of the upper lip
SET = {
 '34': dict(
  half=(".07,-1! .20,-5 .37,-2 .52,-1.5 .68,-5 .82,-6 .94,-3! .86,11 .68,21 .47,24 .27,20 .14,10", "1.1,1 .84,4.5 .52,8.5 .22,5 -.1,2", None, ".05,2! .14,20 .28,32 .47,37 .70,32 .88,19 .97,-1!", "0,0! .16,-15 .30,-11 .42,-15.5 .68,-12 .99,-2!"),
  open=(".05,-1! .19,-7 .37,-4.5 .52,-4 .68,-8 .84,-8.5 .96,-4! .955,17 .87,40 .70,57 .49,62 .30,57 .155,39 .07,16", "1.1,1 .84,4.5 .52,9.5 .22,6 -.1,2", (.50, 60, 10.5, .36), ".02,3! .07,32 .20,60 .34,72 .49,76 .72,71 .92,48 1.0,16 .99,-2!", "0,0! .16,-17 .30,-13.5 .42,-18 .68,-15 .99,-3!"),
  wide=(".02,2! .15,-12 .37,-12 .52,-11 .68,-16 .86,-15 1.0,-3! 1.03,33 .97,70 .79,98 .52,108 .27,100 .09,72 .0,36", "1.2,0 .86,3 .52,9 .20,4 -.1,2", (.50, 104, 14, .34), "-.02,6! -.04,44 .07,88 .28,114 .52,122 .82,112 1.02,78 1.08,34 1.03,-1!", "-.02,4! .13,-22 .30,-21 .42,-25 .68,-24 1.02,-3!"),
  round=(".20,20 .245,1 .39,-9 .56,-10 .725,-1 .80,18 .745,41 .59,53 .41,53 .255,41", None, (.50, 52, 8, .30), ".14,24 .19,46 .37,65 .62,65 .81,47 .87,18", ".14,24 .21,-6 .37,-20 .47,-16 .58,-21 .78,-9 .87,18"),
  pout=(".31,8 .375,-1.5 .52,-4 .665,-1.5 .72,8 .65,18 .51,21 .38,17", None, None, ".25,10 .33,24 .50,32 .69,25 .79,9", ".25,10 .33,-9 .44,-14 .51,-11 .58,-14.5 .71,-9 .79,9"),
  laugh=("-.05,-13! .13,-9 .36,-2 .52,-.5 .70,-6 .88,-14 1.06,-22! 1.01,14 .91,46 .73,70 .50,78 .30,72 .13,50 .01,17", "1.2,-10 .90,1 .52,17 .18,9 -.1,0", (.50, 76, 13, .34), "-.08,-12! -.02,24 .11,60 .30,84 .50,91 .76,83 .97,56 1.07,18 1.09,-22!", "-.08,-14! .13,-20 .30,-13 .42,-15 .68,-17 1.09,-23!")),
 'front': dict(
  half=(".08,1! .20,-3.5 .38,-5 .48,-2.5 .60,-5 .80,-4 .93,0! .85,13 .68,22 .50,24 .32,22 .16,13", "1.1,1 .80,5 .49,8.5 .20,5 -.1,2", None, ".05,3! .15,22 .32,34 .50,37 .69,34 .87,21 .96,2!", ".02,1! .20,-13 .37,-18 .48,-14 .58,-18 .78,-13 .98,0!"),
  open=(".07,1! .20,-6 .38,-8 .48,-5.5 .60,-8 .80,-6.5 .94,0! .925,20 .85,42 .69,57 .49,62 .31,58 .16,43 .08,21", "1.1,1 .80,5.5 .49,10 .20,5.5 -.1,2", (.49, 60, 10.5, .36), ".03,5! .05,34 .15,60 .31,73 .49,77 .70,72 .87,57 .96,32 .98,3!", ".01,2! .20,-15.5 .37,-21 .48,-17 .58,-21 .78,-15.5 .99,1!"),
  wide=(".03,6! .16,-14 .37,-18 .48,-14 .60,-18 .82,-14.5 .97,4! 1.03,42 .96,84 .76,107 .48,112 .23,107 .04,82 -.03,42", "1.2,0 .82,4 .49,9 .18,4 -.1,2", (.49, 107, 14, .34), "-.01,9! -.08,48 .02,96 .22,121 .48,126 .78,120 .98,97 1.08,46 1.01,6!", "-.01,8! .16,-24 .37,-31 .48,-26 .60,-31 .82,-25 1.01,5!"),
  round=(".22,22 .26,2 .39,-9 .49,-10 .60,-9 .74,2 .78,22 .73,42 .59,53 .41,53 .27,42", None, (.49, 52, 8, .30), ".15,24 .20,48 .38,66 .61,66 .80,48 .85,24", ".15,24 .21,-6 .36,-21 .48,-16.5 .60,-21 .79,-6 .85,24"),
  pout=(".32,9 .39,-1 .49,-4 .60,-1 .67,9 .61,18 .49,21 .38,18", None, None, ".25,11 .33,25 .49,32 .66,25 .74,11", ".25,11 .32,-8 .42,-15 .49,-11.5 .57,-15 .67,-8 .74,11"),
  laugh=("-.08,-20! .16,-9 .38,-4 .49,-2 .61,-5 .84,-11 1.08,-24! 1.0,18 .87,54 .67,76 .47,80 .27,74 .09,48 -.03,14", "1.2,-9 .84,3 .49,18 .16,9 -.2,-2", (.48, 78, 13, .34), "-.11,-19! -.07,22 .06,62 .27,88 .47,94 .70,89 .92,66 1.05,26 1.11,-23!", "-.11,-21! .18,-19 .37,-17 .48,-13 .59,-17 .80,-20 1.11,-25!"))}
SET['34']['small'], SET['front']['small'] = SET['34']['pout'], SET['front']['pout']


def _deeper(kind, z):
    """z stretches everything below the mouth line."""
    f = lambda t: None if t is None else ' '.join((lambda x, y: f"{x},{float(y.rstrip('!')) * (z if float(y.rstrip('!')) > 6 else 1):.1f}{'!' if y.endswith('!') else ''}")(*q.split(',')) for q in t.split())
    for S in SET.values(): o, teeth, tongue, low, up = S[kind]; S[kind] = (f(o), teeth, None if tongue is None else (tongue[0], tongue[1] * z, *tongue[2:]), f(low), up)


# Measured on 20 real shots, picture by picture (mouths_measured.md, measure/mouths/shots.json). Women who talk: half about 32, open 43 to 63 thousandths of the head high, mostly below the corners.
_deeper('half', 1.15); _deeper('open', .90)
# Men: open 84 high (a third of it above the corners), half .58 of that, a shout as much above as below. Outlines after moran_close, d91_nero and akira_shout1: straight to the corner, flat above, a bowl below.
MEN = dict(
  half=("0,0! .05,-7 .13,-11 .30,-12.5 .50,-12 .70,-13 .87,-12 .95,-8.5 1,-2.5! .955,9 .87,18 .71,26 .50,29 .29,27 .12,19 .04,9", "1.1,-6 .84,-3 .52,-.5 .22,-2.5 -.1,-6", None, None, None),
  open=("0,0! .05,-13 .14,-21 .31,-23 .50,-22 .69,-23.5 .86,-20.5 .95,-13 1,-2.5! .97,17 .885,34 .71,49 .50,55 .29,51 .115,35 .03,17", "1.1,-15 .84,-12 .52,-8.5 .22,-11 -.1,-15", (.50, 52, 11.5, .36), None, None),
  wide=("0,2! .045,-22 .13,-37 .31,-44 .50,-43 .69,-45 .87,-39 .955,-24 1,-3! .99,36 .90,68 .72,90 .50,97 .28,91 .10,70 .01,37", "1.1,-35 .84,-31 .52,-26 .20,-30 -.1,-35", (.50, 93, 15, .34), None, None))
# LOOK 2: women as on bb_lizzy, ouran_lady, vio_hat (sheets of the real mouths): sharp corners, the upper edge nearly straight, a bowl that gets narrower downward, no teeth, no ring of lipstick; and a shout that is a bowl, not a potato
WOMEN = dict(
  half=("0,0! .18,-4 .36,-2.5 .52,-2 .68,-4.5 .84,-5 1,-2! .90,6 .74,16 .50,20 .28,16 .11,6", None, None, None, None),
  open=("0,0! .16,-5 .36,-4 .52,-3.5 .70,-6 .86,-5 1,-3! .94,11 .81,28 .63,41 .48,44 .33,40 .17,27 .06,10", None, (.49, 46, 0, 0), None, None),
  wide=("0,2! .14,-10 .36,-12 .52,-11 .70,-14 .87,-11 1,-2! .985,24 .88,54 .70,78 .50,85 .30,79 .13,55 .02,26", "1.2,-2 .84,0 .52,3 .20,0 -.1,-2", (.49, 87, 0, 0), None, None))
if LOOK > 1: MEN['wide'] = ("0,2! .05,-18 .15,-32 .33,-38 .50,-37 .69,-39 .86,-33 .95,-18 1,-3! .965,30 .86,62 .70,84 .50,90 .30,85 .14,64 .035,32", "1.1,-30 .84,-26 .52,-21 .20,-25 -.1,-30", (.50, 91, 15, .34), None, None)

# LOOK 2, 'bite' (24 December, 22:25), after d91_nero, bb_hat, chev_front, moran_close, geass_grit seen large: a strip of teeth right under the thick upper line in ALL of them, also when the mouth is only half open; both corners sharp; the upper edge nearly straight and a little tilted; below an uneven bowl, deepest toward the near side. Without teeth and with round ends it was a sausage
MEN2 = dict(
  half=("0,0! .15,-5.5 .36,-8 .58,-8.5 .80,-9.5 1,-7! .93,3 .80,13 .60,19 .42,19 .22,12.5 .09,5", "1.1,-6 .90,-1.5 .70,2.5 .48,3.5 .26,1.5 .10,-1 -.1,-1", None, None, None),
  open=("0,-3! .15,-10 .36,-13.5 .58,-14 .80,-15.5 1,-12! .975,6 .90,25 .74,40 .55,46 .36,42 .18,28 .055,10", "1.1,-11 .88,-3 .66,0 .44,-.5 .22,-3.5 .06,-7 -.1,-9", (.53, 43, 10.5, .36), None, None))


WIDTH = dict(man=dict(half=.185, open=.190, wide=.245), woman=dict(half=.152, open=.158, wide=.180))      # width of the speaking mouth as a part of the head: hardly any change between half and open; the calm mouth line may be shorter


DROP = dict(shut=0, smile=0, frown=0, small=0, pout=0, half=0, round=2, open=6, wide=40, grit=0, laugh=20)      # how far the chin goes down, in thousandths of the head: measured, it stands still until the mouth is 70 high, then .75 for each 1 of height


def speaking(c, view, m, kind, P, painted, line, weight=1.0):
    """Draws half, open, wide, round, pout, laugh. m: turns a row of points (u, v) into the drawing. painted: a woman's painted lips."""
    plain = LOOK > 1; T_ = WOMEN if plain and painted else dict(MEN, **MEN2) if new('bite') else MEN; S, teeth, tongue, low, up = SET[view][kind] if kind not in T_ or (painted and not plain) else T_[kind]; z = 1
    if kind in WIDTH['man']:                                                                                        # as wide as measured, whatever the length of the calm line; never more than a third wider than it
        a, b = (q[0][:2] for q in (m("0,0!"), m("1,0!"))); w = ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** .5 / 236; z = max(1, min(1.45 if kind == 'wide' else 1.33, WIDTH['woman' if painted else 'man'][kind] * (.93 if view == '34' else 1) / w))
    m0 = m; m = lambda t: m0(' '.join((lambda x, y: f"{.5 + (float(x) - .5) * z:.4f},{y}")(*q.split(',')) for q in t.split()))
    O = m(S); cave = P['lip3'] if 'lip3' in P else '#5a1c26'
    if painted and plain and new('mark'): b_ = max(q[1] for q in O); xs = [q[0] for q in O]; xa, xb = min(xs), max(xs); X_ = lambda u: xa + (xb - xa) * u; fill(c, [(X_(.34), b_ + 2.6, 1), (X_(.50), b_ + 2.2, 0), (X_(.68), b_ + 2.5, 1), (X_(.60), b_ + 4.8, 0), (X_(.42), b_ + 4.9, 0)], P['skin2'])        # no paint on the lips: only the shade under the lower one
    elif painted and plain:                                                                                             # colour only where a brush would touch: a thin edge on the upper lip, a short patch under the opening
        n_ = next((i for i in range(1, len(O)) if O[i][2]), 0); b_ = max(q[1] for q in O); xs = [q[0] for q in O]; xa, xb = min(xs), max(xs); X_ = lambda u: xa + (xb - xa) * u; hh = b_ - min(q[1] for q in O)
        if n_: E_ = O[:n_ + 1]; fill(c, E_ + [(x_, y_ - 1.9 * math.sin(math.pi * max(0, min(1, (x_ - xa) / (xb - xa)))) ** .7, 0) for x_, y_, _ in E_[::-1]], P['lip2'])
        d_ = min(2.2, 1.2 + hh * .06); fill(c, [(X_(.30), b_ + d_ - .2, 1), (X_(.50), b_ + d_ + .5, 0), (X_(.70), b_ + d_ - .3, 1), (X_(.62), b_ + d_ + 2.4, 0), (X_(.49), b_ + d_ + 3.1, 0), (X_(.38), b_ + d_ + 2.3, 0)], P['lip'], .88)
    elif painted: L0 = m(low); U0 = m(up); mid = m(".5,6!"); fill(c, L0 + mid, P['lip']); fill(c, U0 + m("1,4! .5,4! 0,4!") if kind not in ('round', 'pout', 'small') else U0 + mid, P['lip2'])
    loose = new('mouth'); fill(c, O, blend(cave, P['lip'], (.34 if kind in ('half', 'pout', 'small') else .16) if not plain else (.62 if kind in ('half', 'pout', 'small') and not loose else .10 if not painted or not loose else .42)))
    with inside(c, O):
        if plain and tongue: xs = [q[0] for q in O]; ys = [q[1] for q in O]; w_, h_ = max(xs) - min(xs), max(ys) - min(ys); c.drawPath(oval((max(xs) + min(xs)) / 2 - w_ * .02, max(ys) + h_ * .10, w_ * .40, h_ * .62), paint(blend(P['lip'], cave, .20))); tongue = None      # the tongue is large: more than half of the opening
        if tongue: u, v, w, h = tongue; a, b = m(f"{u},{v}!")[0][:2]; c.drawPath(oval(a, b, w, v * .236 * h), paint(blend(P['lip'], cave, .22)))
        if teeth and not (loose and kind in ('half', 'pout', 'small') and (painted or not new('bite'))): fill(c, m("-.2,-40! 1.2,-40!") + m(teeth), P.get('teeth', P['eyewhite']))
    n = next((i for i in range(len(O) - 1, 0, -1) if O[i][2]), 0)
    if n and loose:                                                                                                    # one decided line above, thicker toward the corners; below only a touch in the middle: the dark shape does the rest
        dark = blend(line, P['skin_'], .55); ink(c, O[:n + 1], 1.22 * weight, dark, .10, .16, .25, press=[(0, 1.05), (.16, 1.25), (.5, .85), (.84, 1.3), (1, .9)]); D_ = O[n:] + O[:1]; k_ = len(D_)
        if k_ > 4: ink(c, D_[k_ // 2 - 1:k_ // 2 + 2], .62 * weight, dark, .45, .45, .05, weight=0)
    elif n: ink(c, O[:n + 1], (1.0 if not plain else 1.12) * weight, line, .12, .12, .35); ink(c, O[n:] + O[:1], (.74 if not plain else .62) * weight, line, .2, .2, .4)
    else: cline(c, O, line, .80 * weight, closed=True)
    return O


def below(kind): return dict(half=0, open=22, wide=62, round=20, pout=0, small=0, laugh=46).get(kind, 0)          # how far the shadow under the lower lip goes down with it
