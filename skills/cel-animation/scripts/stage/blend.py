"""Finds Blender and hands it the scene."""
import json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
import numpy as np

HINT = 'Blender was not found, so the shadows are a little less exact. To use it, install it from blender.org or set the variable BLENDER to its program file.'


def find():
    for p in (os.environ.get('BLENDER'), shutil.which('blender'), '/opt/homebrew/bin/blender', '/Applications/Blender.app/Contents/MacOS/Blender',
              str(Path.home() / 'Applications/Blender.app/Contents/MacOS/Blender'), r'C:\Program Files\Blender Foundation\Blender\blender.exe'):
        if p and Path(p).exists(): return p
    return None


def run(exe, shots, light, shadows=True):
    """shots: [(geometry, [cameras])] -> for each shot the buffers of each camera."""
    if not os.environ.get('STAGE_BLENDER'):                           # twenty times faster and the same to a hair; STAGE_BLENDER=1 asks Blender itself
        import fast; got = [fast.shoot(cams, light, geo, shadows) for geo, cams in shots]
        if all(g is not None for g in got): return got
    with tempfile.TemporaryDirectory(prefix='stage-') as tmp:
        tmp = Path(tmp); job = dict(light={k: [float(x) for x in v] for k, v in light.items() if k in ('sun', 'lamp')}, shots=[], shadows=shadows); files = []
        for i, (geo, cams) in enumerate(shots):
            V, N, T, O, caster = geo; cast = np.zeros(len(V), bool); cast[caster] = True; np.savez(tmp / ('g%d.npz' % i), V=V.astype('f4'), T=T.astype('i4'), O=O.astype('i4'), cast=cast); cs = []
            for j, c in enumerate(cams): cs.append({k: (v.tolist() if isinstance(v, np.ndarray) else v) for k, v in c.items()}); cs[-1]['file'] = 's%d_%d.npz' % (i, j)
            job['shots'].append(['g%d.npz' % i, cs]); files.append([c['file'] for c in cs])
        (tmp / 'job.json').write_text(json.dumps(job))
        r = subprocess.run([exe, '-b', '--factory-startup', '-Y', '--python-exit-code', '1', '-P', str(Path(__file__).with_name('stage_blender.py')), '--', str(tmp)], capture_output=True, text=True)
        if 'STAGE DONE' not in r.stdout: print('Blender stopped, the pictures are made without it. Its last words:\n' + '\n'.join((r.stdout + r.stderr).strip().splitlines()[-6:]), file=sys.stderr); return None
        out = []
        for fs in files:
            row = []
            for f in fs:
                with np.load(tmp / f) as z: row.append({k: z[k] for k in z.files})
            out.append(row)
        return out


def shoot(exe, cams, light, geo, shadows=True):
    r = run(exe, [(geo, cams)], light, shadows); return r[0] if r else None
