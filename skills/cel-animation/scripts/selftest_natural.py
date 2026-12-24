#!/usr/bin/env python3
"""Does the book open, and does the check tell people from puppets? Ten seconds. The book needs nothing, the check needs numpy."""
import json, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOL = os.path.join(HERE, 'natural.py'); bad = []
run = lambda *a: subprocess.run([sys.executable, '-B', TOOL, *a], capture_output=True, text=True)


def ok(what, good, text=''):
    print(('ok    ' if good else 'FAULT ') + what); bad.extend([] if good else [what]); print(text[-600:] if not good else '', end='' if good else '\n')


names = [l.split()[0] for l in run('list').stdout.splitlines()]; ok('list: %d gestures' % len(names), len(names) >= 8)
for n in names:
    r = run('show', n); ok('show %s: %d words' % (n, len(r.stdout.split())), r.returncode == 0 and 'what goes wrong' in r.stdout and 'measured' in r.stdout and 'picture' in r.stdout, r.stdout + r.stderr)
for q, n in (('he points at her', 'point-at-somebody'), ('she takes the cup of tea', 'reach-for-a-glass-and-drink'), ('they greet each other', 'shake-hands'), ('he leans on the desk', 'lean-on-a-table'), ('she hangs up the telephone', 'telephone-at-the-ear')): ok('find "%s"' % q, run('find', q).stdout.startswith(n))
try: import numpy
except ImportError: numpy = None
if numpy is None: print('no numpy here: the check was not tested')
else:
    # a man of 1.75 who faces -y: x is his left, z up
    body = {'left hip': (.09, 0, .93), 'right hip': (-.09, 0, .93), 'left knee': (.10, -.02, .50), 'right knee': (-.10, -.02, .50), 'left ankle': (.10, .03, .09), 'right ankle': (-.10, .03, .09), 'left shoulder': (.18, 0, 1.43), 'right shoulder': (-.18, 0, 1.43), 'neck': (0, .02, 1.50), 'skull on neck': (0, .01, 1.60), 'nose': (0, -.11, 1.62)}
    hang = {'left elbow': (.23, .02, 1.15), 'left wrist': (.23, -.06, .89), 'right elbow': (-.23, .02, 1.15), 'right wrist': (-.23, -.06, .89)}
    poses = {'hanging arms': (hang, 0), 'arm folded behind the neck, elbow inward': ({**hang, 'left elbow': (.02, -.20, 1.57), 'left wrist': (.26, -.12, 1.68)}, 1), 'both arms straight up and back': ({**hang, 'left elbow': (.16, .22, 1.61), 'left wrist': (.12, .46, 1.73), 'right elbow': (-.16, .22, 1.61), 'right wrist': (-.12, .46, 1.73)}, 1)}
    with tempfile.TemporaryDirectory() as t:
        for n, (arms, code) in poses.items():
            p = os.path.join(t, 'pose.json'); json.dump({'joints': {**body, **arms}}, open(p, 'w')); r = run(p); ok('check, %s: %s' % (n, 'speaks' if code else 'silent'), r.returncode == code, r.stdout + r.stderr)
        json.dump({'joints': {**body, **hang}}, open(p, 'w')); ok('check --as: hanging arms do not point', run(p, '--as', 'point-at-somebody').returncode == 1)
sys.path.insert(0, HERE); import scoop as S                                # the scooping hand: needs no numpy
man = {'left hip': (.09, 0, .93), 'right hip': (-.09, 0, .93), 'left shoulder': (.18, 0, 1.43), 'right shoulder': (-.18, 0, 1.43), 'left elbow': (.23, .02, 1.15), 'left wrist': (.23, -.06, .89)}
arm = lambda e, w: {**man, 'right elbow': e, 'right wrist': w}; up, down = {'right': (0, -.3, .9)}, {'right': (0, 0, -1)}
scoop, far, high = arm((-.23, 0, 1.13), (-.09, -.21, 1.12)), arm((-.33, -.06, 1.17), (-.52, -.24, 1.22)), arm((-.23, -.05, 1.15), (-.10, -.20, 1.33))
ok('a hand that scoops before the belly is named', S.scooping(scoop, up) == ['right'])
ok('palm down, a hand out from the shoulder, a hand at the chest and hanging arms are not', not any(S.scooping(j, p) for j, p in ((scoop, down), (far, up), (high, up), (arm((-.23, .02, 1.15), (-.23, -.06, .89)), up))))
print('ALL GOOD' if not bad else '%d FAULTS' % len(bad)); sys.exit(1 if bad else 0)
