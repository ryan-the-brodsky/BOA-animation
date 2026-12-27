#!/usr/bin/env python3
"""line_state.py: what still holds the film back. Reads what is on the disk, draws nothing, waits in no queue: a few seconds.

  line_state.py [ID ...]     everything that is open, or some shots. 0 = nothing
  line_state.py hook         the hooks of the main plugin ask (line.json, "guard": "measure"): is what was changed in this turn finished, may this film be handed over? The last lines say what is open
In a program: import line_state; line_state.state()['shots']['202']['faults'].

faults  somebody or a program has seen it, and it stands: written on the picture of a rough cut (reel.py)
open    a program broke while it was drawn; drawn anew and not filmed; filmed and not seen by the line; refused by the gate of this kit; claimed by one and not decided; a question that nobody has been asked. What was never asked is open, never passed"""
import json, os, re, subprocess, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'kit')); sys.dont_write_bytecode = True
import where
if __name__ == '__main__': where.python()
FILM = where.film()


def rd(f, other=None):
    try: return json.load(open(f, encoding='utf-8'))
    except (OSError, ValueError): return other


def newer(order):
    """Filmed since the line has looked: this piece of film is not the one that hand_over.py has joined"""
    P = (rd(FILM + '/out/line/copy.json') or {}).get('film', {}).get('pieces', {}); of = lambda s: [s.st_size, int(s.st_mtime)]; return [i for i in order if os.path.exists(f := f'{FILM}/out/proof/{i}.mp4') and P.get(i) != of(os.stat(f))]


def line_next():
    r = subprocess.run([sys.executable, '-B', str(where.skill() / 'scripts/line.py'), 'next', FILM, 'json'], capture_output=True, text=True)
    try: return json.loads(r.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError): raise RuntimeError(f'line.py next: {(r.stderr or r.stdout).strip()[-200:]}') from None


def state():
    import cut as M, gate
    if not M.CUTS: M.load()
    L = FILM
    if not os.path.exists(L + '/shots.csv'): return dict(film=['the film does not stand on the line yet, so nothing has been asked: cel hand_over, then cel line round . free'], shots={})
    order = M.ORDER; S = {i: dict(faults=[], open=[]) for i in order}; out = dict(film=[], shots=S)
    def add(i, kind, say):
        if i in S and say not in S[i][kind]: S[i][kind].append(say)
    old, new = M.stale('proof'), newer(order)
    import names; out['film'] += [f'a program is broken: {names.say(f, r)}' for f, L in names.film().items() for r in L]
    for i in order:
        if os.path.exists(f := f'{FILM}/out/proof/{i}.broke'): add(i, 'open', 'could not be drawn: ' + open(f, encoding='utf-8').read())
    for i, w in old.items(): add(i, 'open', f'drawn anew and not filmed ({w})')
    for i in new: add(i, 'open', 'filmed anew, and the line has not seen it')
    for i in order:                                              # the gate of this kit
        g = rd(f'{FILM}/out/gate/{i}.json')
        if g is None: add(i, 'open', 'has not been before the gate')
        elif not g.get('pass'): [add(i, 'open', 'the gate: ' + w) for w in g.get('why') or ['refused']]
        elif young := gate.unasked(g): add(i, 'open', 'was never asked: ' + ', '.join(young))
    q = line_next(); of = lambda f: f.get('shots') or []; many = len(order)
    for f in q['faults']:
        if len(of(f)) == many or not of(f): out['film'].append(f"{f['say']} [{f['gate']}]")
        else: [add(i, 'faults', f"{f['say']} [{f['gate']} {f['key']}]") for i in of(f)]
    for f in q.get('hints', ()):
        [add(i, 'open', f"nobody has said yes, no or small to: {f['say']} [{f['gate']} {f['key']}]") for i in (of(f) if len(of(f)) < many / 3 else [])]
    never, dumb = {}, {}
    for g, k, s in q['look']: [never.setdefault(i, []).append(g) for i in s if len(s) < many]
    for g, k, s in q['measure']: [dumb.setdefault(i, []).append(g) for i in s if len(s) < many]
    for i, g in dumb.items(): add(i, 'open', f"not measured: {', '.join(dict.fromkeys(g))}")
    for i, g in never.items(): add(i, 'open', f"nobody has been asked, or not everybody has answered: {', '.join(dict.fromkeys(g))}")
    import hand_over; hand_over.took_new(); c = rd(L + '/out/line/claims.json') or {}
    for x in c.get('claims', ()):                                # arms, hands and necks, looked at by somebody who did not draw them
        w = f"{x['who']}, {x['part']}: {x['judge'] or x['says']}"
        for i in x['shots']:
            same = i not in new and i not in old and x.get('prints', {}).get(i) in (None, (rd(f'{L}/out/line/kept/{i}.json') or {}).get('print'))
            add(i, *(('faults', w + ' [swarm]') if x['state'] == 'FAULT' and same else ('open', (f'one checker claims, and nobody has decided: {w}' if same else f'was claimed before it was drawn anew, and nobody has looked again: {w}'))))
    for x in c.get('nobody_has_seen', ()): add(x['picture'].rpartition('_')[0], 'open', f"nobody could see it: {x['who']}, {x['part']}: {x['why']}")
    return out


# ---- in words ------------------------------------------------------------------------------------------------------------------------
GROUPS = [('could not be drawn', 'repair the program, then film them: cel cut proof {s}'), ('drawn anew and not filmed', 'film them: cel cut proof {s}'), ('has not been before the gate', 'film them: cel cut proof {s}'), ('was never asked', 'it is asked by itself, and nothing is filmed for it: cel cut proof {s}'), ('the gate: not looked at yet', 'cel hand_over, cel line round . (this one costs tokens), then cel cut proof {s}'), ('the gate:', 'repair the cause, then film them: cel cut proof {s}'), ('filmed anew', 'cel hand_over, cel line round . free {s}'),
          ('not measured', 'cel line round . free {s}'), ('was claimed', 'somebody who did not draw them has to look again'), ('one checker', 'look at them large and decide'), ('nobody', 'cel line round . (this one costs tokens)')]


def touched(what, st):
    """Shots that show one of these files. What a shot is drawn with stands beside its piece of film."""
    names = {os.path.basename(w) for w in what}; out = []
    for i, s in st['shots'].items():
        uses = {u.partition(':')[0] for u in (rd(f'{FILM}/out/proof/{i}.json') or {}).get('uses', ())}
        if uses & names or any(w.startswith(('drawn anew', 'filmed anew')) for w in s['open']): out.append(i)
    return out


def brief(st, ids):
    """At most a dozen lines: faults first, then what is open, the earliest step of each shot"""
    S = st['shots']; out = [f'  the whole film: {w[:230]}' for w in st['film'][:3]]; bad = [i for i in ids if S[i]['faults']]; out += [f"  {i}: {S[i]['faults'][0][:200]}" + (f" (and {len(S[i]['faults']) - 1} more)" if len(S[i]['faults']) > 1 else '') for i in bad[:5]] + ([f"  and faults in {len(bad) - 5} more: {' '.join(bad[5:20])}"] if len(bad) > 5 else [])
    left = [i for i in ids if S[i]['open']]
    for head, do in GROUPS:
        mine = [i for i in left if any(w.startswith(head) for w in S[i]['open'])]; left = [i for i in left if i not in mine]
        if mine:
            W = list(dict.fromkeys(re.sub(r' \(picture \d+\)$', '', w) for i in mine for w in S[i]['open'] if w.startswith(head))); say = W[0] if len(W) == 1 or head in ('the gate:', 'the gate: not looked at yet', 'nobody', 'one checker', 'was claimed', 'not measured') else head + (' (' + ', '.join(list(dict.fromkeys(x for w in W for x in w.partition('(')[2].rstrip(')').split(', ')))[:6]) + ')' if '(' in W[0] else '')
            out.append(f"  {len(mine)} shot{'s' * (len(mine) > 1)}: {' '.join(mine[:9])}{' ...' if len(mine) > 9 else ''}: {say[:110]}{' ...' if len(say) > 110 else ''}{f' (and {len(W) - 1} other things)' if len(W) > 1 and say == W[0] else ''}. Next: {do.format(s=' '.join(mine[:9]) + (' ...' if len(mine) > 9 else ''))[:150]}")
    open_ = [i for i in ids if S[i]['faults'] or S[i]['open']]
    if not S: return True, st['film']
    return bool(open_ or st['film']), ([f'{len(open_)} of {len(ids)} shots are not through' + (f', {len(bad)} of them have a fault that stands' if bad else '')] if open_ or st['film'] else []) + out


def main(W):
    st = state(); ids = [w for w in W if w in st['shots']]
    if W == ['hook'] and os.environ.get('CEL_EVENT') == 'end':                                                             # the end of a turn: only what was changed in it
        T = sorted((rd(FILM + '/out/line/guard.json') or {}).get('turns', {}).values(), key=lambda t: t.get('since', 0)); what = os.environ['CEL_CHANGED'].splitlines() if 'CEL_CHANGED' in os.environ else T[-1].get('what', []) if T else []; st, ids = dict(st, film=[]), touched(what, st)
        if not ids: return print('nothing is open') or 0
    if ids and W != ['hook']:
        for i in ids: s = st['shots'][i]; print(i, *([f'\n   FAULT {w}' for w in s['faults']] + [f'\n   open  {w}' for w in s['open']] or ['through']))
        return int(any(st['shots'][i]['faults'] or st['shots'][i]['open'] for i in ids))
    no, out = brief(st, ids or list(st['shots'])); print('\n'.join(out[:14]) or 'nothing is open'); return int(no)


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
