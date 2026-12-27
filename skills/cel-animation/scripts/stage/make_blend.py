"""Makes Body.blend: all finished bodies as rigs that can be posed but not broken.
    blender --background --python make_blend.py -- Body.blend"""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.dont_write_bytecode = True
import bpy, math
import numpy as np
from mathutils import Matrix, Vector, Quaternion
import bodies, body as B, limits
from pose import Person, SHAPES, hand

S = ('.L', '.R')
F = ('thumb', 'index', 'middle', 'ring', 'little')
NAME = {'root': 'hips', 'spine05': 'spine 1', 'spine04': 'spine 2', 'spine03': 'spine 3', 'spine02': 'spine 4', 'spine01': 'spine 5', 'neck01': 'neck 1', 'neck02': 'neck 2', 'neck03': 'neck 3', 'head': 'head', 'jaw': 'jaw'}
for s in S:
    NAME.update({a + s: b + s for a, b in dict(eye='eye', clavicle='collar', upperarm02='upper arm', lowerarm01='forearm', wrist='hand', upperleg02='thigh', lowerleg01='shin', foot='foot', toes='toes', shoulder01='help shoulder', upperarm01='help upper arm', lowerarm02='help forearm', upperleg01='help thigh', lowerleg02='help shin', pelvis='help hip').items()})
    NAME.update({'metacarpal%d' % k + s: 'palm %d' % k + s for k in range(1, 5)}); NAME.update({'finger%d-%d' % (f + 1, k) + s: '%s %d' % (F[f], k) + s for f in range(5) for k in (1, 2, 3)})
HELP = {'shoulder01': 'clavicle', 'upperarm01': 'upperarm02', 'lowerarm02': 'lowerarm01', 'upperleg01': 'root', 'lowerleg02': 'lowerleg01', 'pelvis': 'root'}
POSES = ['stand', 'contrapposto', 'walk', 'sit', 'kneel', 'crouch', 'all fours', 'lie on the back', 'lie on the side', 'lean back', 'lean side']
R = math.radians


def material(name, light, dark):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); n = t.nodes.new; d = n('ShaderNodeBsdfDiffuse'); r = n('ShaderNodeShaderToRGB'); c = n('ShaderNodeValToRGB'); e = n('ShaderNodeEmission'); o = n('ShaderNodeOutputMaterial'); c.color_ramp.interpolation = 'CONSTANT'; c.color_ramp.elements[0].color = (*dark, 1); c.color_ramp.elements[1].position = .12; c.color_ramp.elements[1].color = (*light, 1)
    for a, b in ((d.outputs[0], r.inputs[0]), (r.outputs[0], c.inputs[0]), (c.outputs[0], e.inputs[0]), (e.outputs[0], o.inputs[0])): t.links.new(a, b)
    m.diffuse_color = (*light, 1); return m


def shapes():
    """Wire forms for the handles."""
    out = {}; col = bpy.data.collections.new('handle forms')
    ring = [(math.cos(a) * .5, 0, math.sin(a) * .5) for a in np.linspace(0, 2 * math.pi, 24, endpoint=False)]; cube = [(x, y, z) for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)]
    for n, v, e in (('ring', ring, [(i, (i + 1) % 24) for i in range(24)]), ('cube', cube, [(i, j) for i in range(8) for j in range(i) if sum(a != b for a, b in zip(cube[i], cube[j])) == 1]), ('cross', [(-.5, 0, 0), (.5, 0, 0), (0, -.5, 0), (0, .5, 0), (0, 0, -.5), (0, 0, .5)], [(0, 1), (2, 3), (4, 5)])):
        m = bpy.data.meshes.new('handle ' + n); m.from_pydata(v, e, []); out[n] = bpy.data.objects.new('handle ' + n, m); col.objects.link(out[n])
    return out


def rig(who, spec, forms, mats, where):
    b = B.Body(name=who, locked=True, **spec); J, T, k = b.J, b.T, b.H / 1.8; names = B.data()['bones']; arm = bpy.data.armatures.new(who); ob = bpy.data.objects.new(who + ' rig', arm); where.objects.link(ob); bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT'); E = {}

    def bone(n, head, tail, z=None, parent=None, deform=True):
        e = arm.edit_bones.new(n); e.head, e.tail = Vector(head), Vector(tail); e.use_deform = deform; e.inherit_scale = 'NONE'
        if z is not None: e.align_roll(Vector(z))
        if parent: e.parent = arm.edit_bones[parent]
        E[n] = e; return e
    end = {'root': J['root'] + [0, 0, .10 * k], 'spine05': J['spine04'], 'spine04': J['spine03'], 'spine03': J['spine02'], 'spine02': J['spine01'], 'spine01': J['neck01'], 'neck01': J['neck02'], 'neck02': J['neck03'], 'neck03': J['head'], 'head': b.V[b.marks['crown']] * [0, 0, 1] + J['head'] * [1, 1, 0]}
    for s in S:
        end.update({'clavicle' + s: J['upperarm01' + s], 'upperarm02' + s: J['lowerarm01' + s], 'lowerarm01' + s: J['wrist' + s], 'wrist' + s: J['finger3-1' + s], 'upperleg02' + s: J['lowerleg01' + s], 'lowerleg01' + s: J['foot' + s], 'foot' + s: J['toes' + s], 'eye' + s: J['eye' + s] - [0, .03 * k, 0]})
    order = [n for n in B.ORDER] + [h + s for h in HELP for s in S]
    for n in order:
        base, s = (n[:-2], n[-2:]) if n[-2] == '.' else (n, ''); par = B.PARENT.get(n) if base not in HELP else HELP[base] + (s if HELP[base] != 'root' else ''); head = b.pivot[n] if n in b.pivot else J[n]; tail = end.get(n, T[n])
        if base in HELP: tail = head + (np.asarray(end.get(HELP[base] + s, T[n])) - J.get(HELP[base] + s, J['root'])) * .5 if base in ('upperarm01', 'lowerarm02', 'lowerleg02') else T[n]
        if base == 'upperleg01': tail = head + (J['lowerleg01' + s] - J['upperleg01' + s]) * .4
        if np.linalg.norm(np.asarray(tail) - head) < .004: tail = head + np.array([0, 0, .03 * k])
        z = None; a, l = (b.arm[s[1]], b.leg[s[1]]) if s else (None, None)
        if base in ('upperarm02', 'lowerarm01', 'upperarm01', 'lowerarm02'): z = np.cross(a['h'], a['d'] if base.startswith('upper') else a['f'])                    # the x axis of the bone is the hinge
        elif base in ('upperleg02', 'lowerleg01', 'upperleg01', 'lowerleg02'): z = np.cross(l['h'], l['d'] if base.startswith('upper') else l['f'])
        elif base == 'wrist' or base.startswith('finger') and base[6] != '1' or base.startswith('meta'): z = -a['n']
        elif base.startswith('finger1'): z = np.cross(B.unit(np.cross(J['finger1-2' + s] - J['finger1-1' + s], T['finger1-3' + s] - J['finger1-3' + s])), B.unit(tail - head))
        elif base in ('foot', 'toes'): z = (0, 0, 1)
        elif not s: z = (0, 1, 0)
        bone(NAME[n], head, tail, z, NAME[par] if par else None)
    for s in S:                                                       # handles
        w = arm.edit_bones['hand' + s]; h = bone('HAND' + s, w.head, w.tail, deform=False); h.roll = w.roll; f = arm.edit_bones['foot' + s]; h = bone('FOOT' + s, f.head, f.tail, deform=False); h.roll = f.roll
        e = J['lowerarm01' + s]; m = B.unit(e - (J['upperarm01' + s] + J['wrist' + s]) / 2); m = m if np.linalg.norm(e - (J['upperarm01' + s] + J['wrist' + s]) / 2) > .002 else np.array([0, 1., 0]); p = e + m * .35 * k; bone('ELBOW' + s, p, p + [0, 0, .06 * k], deform=False); c = arm.edit_bones['collar' + s]; h = bone('help collar' + s, c.head, c.head + (Vector(p) - c.head).normalized() * .1, None, NAME['spine01'], deform=False); h.roll = 0
        e = J['lowerleg01' + s]; p = e + B.unit(b.leg[s[1]]['front']) * .45 * k; bone('KNEE' + s, p, p + [0, 0, .06 * k], deform=False)
    p = (J['eye.L'] + J['eye.R']) / 2 - [0, 1.2 * k, 0]; bone('LOOK', p, p + np.array([0, 0, .08 * k]), deform=False)

    def pole(first, second, target):
        A, C, P = arm.edit_bones[first], arm.edit_bones[second], arm.edit_bones[target].head; n = (C.tail - A.head).cross(P - A.head); v = n.cross(A.tail - A.head); x = A.x_axis; a = x.angle(v); return -a if x.cross(v).angle(A.tail - A.head) < 1 else a
    angles = {t + s: pole(a + s, c + s, t + s) for s in S for a, c, t in (('upper arm', 'forearm', 'ELBOW'), ('thigh', 'shin', 'KNEE'))}
    rest = {n: np.array(e.matrix.to_3x3()) for n, e in E.items()}; heads = {n: np.array(e.head) for n, e in E.items()}; bpy.ops.object.mode_set(mode='POSE'); pb = ob.pose.bones; tab = limits.TABLE

    def limit(n, x, y, z):
        c = pb[n].constraints.new('LIMIT_ROTATION'); c.owner_space = 'LOCAL'; c.use_transform_limit = True
        for ax, (lo, hi) in zip('xyz', (x, y, z)): setattr(c, 'use_limit_' + ax, True); setattr(c, 'min_' + ax, R(lo)); setattr(c, 'max_' + ax, R(hi))
        return c
    for p in pb:
        p.rotation_mode = 'QUATERNION'; p.lock_scale = (True,) * 3; p.lock_location = (not (p.name.isupper() or p.name[:-2].isupper() or p.name == 'hips'),) * 3; p.ik_stretch = 0
    share = {'spine 1': (.24, .24, .06), 'spine 2': (.24, .24, .12), 'spine 3': (.20, .22, .22), 'spine 4': (.18, .18, .32), 'spine 5': (.14, .12, .28)}; t = lambda k: (tab[k][0][1], tab[k][1][1])
    for n, (a, c, d) in share.items(): f, bk = t('spine bend'); le, tw = t('spine lean')[0], t('spine twist')[0]; limit(n, *order_axes(rest[n], (-bk * a, f * a), (-le * c, le * c), (-tw * d, tw * d)))
    for n, w in (('neck 1', .22), ('neck 2', .22), ('neck 3', .22), ('head', .34)): f, bk = t('head nod'); limit(n, *order_axes(rest[n], (-bk * w, f * w), (-t('head tilt')[0] * w,) * 1 + (t('head tilt')[0] * w,), (-t('head turn')[0] * w, t('head turn')[0] * w)))
    for s in S:
        q = 1 if s == '.L' else -1
        for low, up, hand, po, top in (('forearm', 'upper arm', 'HAND', 'ELBOW', 150), ('shin', 'thigh', 'FOOT', 'KNEE', 158)):
            c = pb[low + s].constraints.new('IK'); c.target, c.subtarget, c.pole_target, c.pole_subtarget = ob, hand + s, ob, po + s; c.pole_angle = angles[po + s]; c.chain_count = 2; c.use_stretch = False; c.iterations = 100
            p = pb[low + s]; p.lock_ik_y = p.lock_ik_z = True; p.use_ik_limit_x = True; bend = rest_bend(b, s[1], low); p.ik_min_x, p.ik_max_x = R(-bend), R(top - bend)
        for a, h in (('hand', 'HAND'), ('foot', 'FOOT')): c = pb[a + s].constraints.new('COPY_ROTATION'); c.target, c.subtarget = ob, h + s
        f, bk = t('bend'); th, li = t('side'); fo = t('forearm')[0]; x, z = (-bk - 5, f), ((-li, th) if q > 0 else (-th, li)); limit('hand' + s, x, (-fo, fo), z); u, dn = t('foot'); limit('foot' + s, *foot_axes(u, dn))
        c = pb['help collar' + s].constraints.new('DAMPED_TRACK'); c.target, c.subtarget, c.track_axis = ob, 'ELBOW' + s, 'TRACK_Y'; c = pb['collar' + s].constraints.new('COPY_ROTATION'); c.target, c.subtarget, c.influence, c.mix_mode = ob, 'help collar' + s, .2, 'BEFORE'; c.owner_space = c.target_space = 'LOCAL'; limit('collar' + s, (-25, 25), (-12, 12), (-32, 32))
        c = pb['eye' + s].constraints.new('DAMPED_TRACK'); c.target, c.subtarget, c.track_axis = ob, 'LOOK', 'TRACK_Y'; limit('eye' + s, (-30, 30), (0, 0), (-38, 38))
        for n, of, part, axis in (('help shoulder', 'upper arm', .45, 'xyz'), ('help forearm', 'hand', .75, 'y'), ('help thigh', 'thigh', .8, 'xyz'), ('help shin', 'foot', .4, 'y')):
            c = pb[n + s].constraints.new('COPY_ROTATION'); c.target, c.subtarget, c.influence = ob, of + s, part; c.owner_space = c.target_space = 'LOCAL'; c.use_x, c.use_y, c.use_z = ('x' in axis, 'y' in axis, 'z' in axis)
        H = pb['HAND' + s]; H['curl'] = .25; H['spread'] = .0; H.id_properties_ui('curl').update(min=0., max=1., description='0 flat hand, 1 fist'); H.id_properties_ui('spread').update(min=0., max=1.)
    for n, form, size in [('hips', 'ring', 4.2), ('LOOK', 'cross', 1.2)] + [(h + s, f, z) for s in S for h, f, z in (('HAND', 'cube', 1.), ('FOOT', 'cube', 1.1), ('ELBOW', 'cross', 1.2), ('KNEE', 'cross', 1.2))]: pb[n].custom_shape = forms[form]; pb[n].custom_shape_scale_xyz = (size,) * 3
    handles = arm.collections.new('handles'); body_ = arm.collections.new('body'); inner = arm.collections.new('inside, not for posing'); inner.is_visible = False
    for bo in arm.bones: (handles if bo.name.isupper() or bo.name[:-2].isupper() or bo.name == 'hips' else inner if bo.name.startswith(('help', 'palm')) or bo.name[:-2].rstrip('123 ') in F else body_).assign(bo)
    ob.show_in_front = True; arm.display_type = 'STICK'; ob.lock_scale = (True,) * 3
    bpy.ops.object.mode_set(mode='OBJECT')
    # the skin
    cut = B.surface(b, 0); V, m = b.V.copy(), len(b.faces); V[cut['i']] += cut['w'] * (V[cut['j']] - V[cut['i']]); W = np.zeros((len(V), len(names))); np.add.at(W, (np.arange(len(V))[:, None], b.wi), b.wt); W[cut['i']] += cut['w'] * (W[cut['j']] - W[cut['i']])        # corners put on collar, cuffs, waist and hems
    same = cut['part'][:m] == cut['part'][m:]; faces = [tuple(f) for f in b.faces[same].tolist()] + [tuple(f) for f in cut['T'][:m][~same].tolist()] + [tuple(f) for f in cut['T'][m:][~same].tolist()]; part = np.concatenate([cut['part'][:m][same], cut['part'][:m][~same], cut['part'][m:][~same]])
    belt = [np.unique([i for f, p in zip(faces, part) if B.PARTS[p] == n for i in f]) for n in ('hips', 'torso')]; V[np.intersect1d(*belt), 2] = J['upperleg01.L'][2] + .115 * k        # the waist is one straight line
    me = bpy.data.meshes.new(who); me.from_pydata([tuple(v) for v in np.round(V * 4096) / 4096], [], faces); me.shade_smooth(); mo = bpy.data.objects.new(who, me); where.objects.link(mo); mo.parent = ob; mo.lock_location = mo.lock_rotation = mo.lock_scale = (True,) * 3; mo.hide_select = True
    for m in mats: me.materials.append(m)
    cloth = [0 if p.split('.')[0] in ('head', 'neck', 'hand', *F, 'foot') else 1 if p.split('.')[0] in ('torso', 'upper arm', 'forearm') else 2 for p in B.PARTS]; me.polygons.foreach_set('material_index', np.array(cloth)[part].astype('i4'))
    for i, n in enumerate(names):
        w = W[:, i]; ix = np.nonzero(w > .004)[0]
        if not len(ix): continue
        g = mo.vertex_groups.new(name=NAME[n]); q = np.round(w[ix] * 63) / 63
        for v in np.unique(q[q > 0]): g.add([int(x) for x in ix[q == v]], float(v), 'REPLACE')
    m = mo.modifiers.new('pose', 'ARMATURE'); m.object = ob; m.use_deform_preserve_volume = True; c = mo.modifiers.new('flesh', 'CORRECTIVE_SMOOTH'); c.iterations = 6; c.factor = .5; c.use_only_smooth = False; c.rest_source = 'ORCO'; s_ = mo.modifiers.new('fine', 'SUBSURF'); s_.levels, s_.render_levels = 0, 1
    fingers(ob, b, rest); poses(ob, b, rest, heads); return ob, mo, b


def order_axes(M, bend, lean, twist):
    """Trunk and head: the bone's own x is the axis of bending, y of twisting, z of leaning; signs from the resting bone."""
    sg = lambda ax, r: r if ax > 0 else (-r[1], -r[0]); return sg(M[0, 0], bend), sg(M[2, 1], twist), sg(M[1, 2], lean)


def foot_axes(up, down): return (-down, up), (-25, 25), (-25, 25)


def rest_bend(b, x, low):
    a = b.arm[x] if low == 'forearm' else b.leg[x]; return float(B.angle(a['d'], a['f']))


def fingers(ob, b, rest):
    """The hands of the stage on one slider: 0 flat, .25 relaxed, 1 fist; and one that spreads the fingers."""
    pb = ob.pose.bones; ob.animation_data_create(); acts = []
    def turn(n, M, f): pb[n].rotation_quaternion = Matrix(rest[n].T @ M @ rest[n]).to_quaternion(); pb[n].keyframe_insert('rotation_quaternion', frame=f)
    for name, keys in (('open to fist', ((0, 'flat'), (25, 'relaxed'), (100, 'fist'))), ('spread', ((0, None), (100, 'spread')))):
        a = bpy.data.actions.new('%s: hand, %s' % (b.name, name)); a.use_fake_user = True; ob.animation_data.action = a; acts.append(a)
        for f, shape in keys:
            for s in S:
                G = hand(b, s[1], shape)[0] if shape and name != 'spread' else None
                for i in range(1, 6):
                    fan = 0 if shape is None or i == 1 else SHAPES['spread']['fan'][i - 2] - SHAPES['relaxed']['fan'][i - 2]
                    for k in (1, 2, 3):
                        n = 'finger%d-%d' % (i, k) + s
                        if G: turn(NAME[n], (G['finger%d-%d' % (i, k - 1) + s].T if k > 1 else np.eye(3)) @ G[n], f)
                        elif k == 1: turn(NAME[n], B.rot(np.cross(b.arm[s[1]]['g'], b.arm[s[1]]['a']), fan), f)
    for p in pb: p.rotation_quaternion = (1, 0, 0, 0)
    ob.animation_data.action = None
    for s in S:
        for i in range(5):
            for k in (1, 2, 3):
                for a, prop in zip(acts, ('curl', 'spread')):
                    if prop == 'spread' and k > 1: continue
                    c = pb['%s %d' % (F[i], k) + s].constraints.new('ACTION'); c.name = prop; c.action = a; c.action_slot = a.slots[0]; c.use_eval_time = True; c.frame_start, c.frame_end = 0, 100; c.mix_mode = 'BEFORE_FULL'
                    d = c.driver_add('eval_time').driver; d.type = 'SUM'; v = d.variables.new(); v.targets[0].id = ob; v.targets[0].data_path = 'pose.bones["HAND%s"]["%s"]' % (s, prop)


def poses(ob, b, rest, heads):
    """The named poses as keys, one every ten pictures, a marker for each."""
    pb = ob.pose.bones; want = {}
    for i, name in enumerate(POSES):
        p = Person(b, {'pose': name, 'phase': .02}); G, P = p.whole(); f = 10 * i
        def turn(n, M): q = Matrix(rest[n].T @ M @ rest[n]).to_quaternion(); pb[n].rotation_quaternion = q; pb[n].keyframe_insert('rotation_quaternion', frame=f)
        def put(n, at): pb[n].location = Vector(rest[n].T @ (np.asarray(at) - heads[n])); pb[n].keyframe_insert('location', frame=f)
        turn('hips', G['root']); put('hips', P['root'])
        for n in ('spine05', 'spine04', 'spine03', 'spine02', 'spine01', 'neck01', 'neck02', 'neck03', 'head'): turn(NAME[n], G[B.PARENT[n]].T @ G[n])
        for s in S:
            turn('collar' + s, np.eye(3)); want['collar' + s, f] = Matrix(rest['collar' + s].T @ G['spine01'].T @ G['clavicle' + s] @ rest['collar' + s]).to_quaternion()
            turn('HAND' + s, G['wrist' + s]); put('HAND' + s, P['wrist' + s]); turn('FOOT' + s, G['foot' + s]); put('FOOT' + s, P['foot' + s]); turn('toes' + s, G['foot' + s].T @ G['toes' + s])
            for h, a, m, e, far in (('ELBOW', 'upperarm02', 'lowerarm01', 'wrist', .35), ('KNEE', 'upperleg02', 'lowerleg01', 'foot', .45)):
                A, M_, Z = P[a + s], P[m + s], P[e + s]; w = B.unit(Z - A); o = M_ - A - ((M_ - A) @ w) * w; o = o if np.linalg.norm(o) > .004 else (p.R @ [0, 1. if h == 'ELBOW' else -1., 0]) * .1; put(h + s, M_ + B.unit(o) * far * b.H / 1.8)
        e = (P['eye.L'] + P['eye.R']) / 2; put('LOOK', e + G['head'] @ [0, -1.2 * b.H / 1.8, 0])
    for i in range(len(POSES)):
        bpy.context.scene.frame_set(10 * i); e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
        for s in S: n = 'collar' + s; q = e.pose.bones[n]; got = (ob.data.bones[n].parent.matrix_local.inverted() @ ob.data.bones[n].matrix_local).inverted() @ (q.parent.matrix.inverted() @ q.matrix); want[n, 10 * i] = got.to_quaternion().inverted() @ want[n, 10 * i]
    for (n, f), q in want.items(): pb[n].rotation_quaternion = q; pb[n].keyframe_insert('rotation_quaternion', frame=f)
    act = ob.animation_data.action; act.name = b.name + ' poses'; act.use_fake_user = True
    curves = act.fcurves if hasattr(act, 'fcurves') else [c for l in act.layers for st in l.strips for bag in st.channelbags for c in bag.fcurves]
    for c in curves:
        for k in c.keyframe_points: k.interpolation = 'CONSTANT'


READ = """BODY.BLEND: people with true measures, to be posed, not to be changed.

Every bone has a fixed length and place, no scale; joints stop where a person's joints stop.
1. Collections (top right): one for each body. Tick the ones you need. Click the rig, press Ctrl Tab for Pose Mode.
2. The time line holds the named poses, one every ten pictures (markers). Go to one and start from there.
3. Grab (G) and turn (R): the ring = hips, cubes = hands and feet, crosses = where elbows, knees and eyes point. The sticks of trunk, neck, head and collar bones only turn.
   HAND: in the side bar, Item, Properties: curl 0 (flat) to 1 (fist), spread.
   A hand that is too far away is not reached: the arm never stretches. Move the hips or bend the trunk.
4. The sun is the light of the picture; the materials have two tones, light and shadow. Move the camera, press F12: tones and lines. Only lines: View Layer, override material 'paper'.
5. Do not key scale, do not go into Edit Mode.

The bodies come from MakeHuman, released into the public domain (CC0), brought to the measures of de Leva 1996 and ANSUR II 2015. This file is CC0 as well: use it for whatever you like.
"""


def private(f):
    """Blender writes the home folder of whoever saves into the file (its window for opening files). Emptied, so that the file can be given away."""
    import re, zstandard
    d = zstandard.ZstdDecompressor().stream_reader(f.read_bytes(), read_across_frames=True).read(); home = re.escape(str(Path.home()).encode())
    f.write_bytes(zstandard.ZstdCompressor(level=9).compress(re.sub(home + rb'[^\0]*', lambda m: b'\0' * len(m[0]), d)))


def main():
    out = sys.argv[sys.argv.index('--') + 1]; only = sys.argv[sys.argv.index('--') + 2:]; bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; forms = shapes(); mats = [material('head, hands, shoes', (.72, .70, .64), (.20, .19, .17)), material('shirt', (.46, .52, .57), (.09, .11, .13)), material('trousers', (.23, .26, .29), (.045, .05, .06))]; paper = material('paper', (1, 1, 1), (.72, .72, .72)); paper.use_fake_user = True; ground = material('floor', (.80, .80, .80), (.45, .45, .45))
    first = None
    for who, spec in bodies.TYPES.items():
        if only and who not in only: continue
        col = bpy.data.collections.new(who); sc.collection.children.link(col); rig(who, spec, forms, mats, col); first = first or col; print('made', who, flush=True)
    for i, n in enumerate(POSES): sc.timeline_markers.new(n, frame=10 * i)
    sc.frame_start, sc.frame_end = 0, 10 * (len(POSES) - 1); sc.frame_set(0); room = bpy.data.collections.new('room'); sc.collection.children.link(room)
    me = bpy.data.meshes.new('floor'); me.from_pydata([(-40, -40, 0), (40, -40, 0), (40, 40, 0), (-40, 40, 0)], [], [(0, 1, 2, 3)]); me.materials.append(ground); fl = bpy.data.objects.new('floor', me); room.objects.link(fl); fl.hide_select = True; fl.data.materials[0].use_backface_culling = False
    la = bpy.data.lights.new('sun', 'SUN'); la.energy = 3.2; la.angle = 0; so = bpy.data.objects.new('sun', la); so.rotation_euler = (R(45), 0, R(-35)); so.location = (-2, -2, 4); room.objects.link(so)
    ca = bpy.data.cameras.new('camera'); ca.lens = 50; co = bpy.data.objects.new('camera', ca); co.location = (0, -5, 1.4); co.rotation_euler = (R(85.5), 0, 0); room.objects.link(co); sc.camera = co
    sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE_NEXT'; sc.render.resolution_x, sc.render.resolution_y = 1600, 900; sc.view_settings.view_transform = 'Standard'; sc.render.use_freestyle = True
    w = bpy.data.worlds.new('air'); sc.world = w; w.use_nodes = True; k = w.node_tree; k.nodes.clear(); a, l, o = (k.nodes.new('ShaderNode' + n) for n in ('Background', 'LightPath', 'OutputWorld')); a.inputs[0].default_value = (.80, .80, .80, 1)        # a light grey wall that gives no light
    k.links.new(l.outputs['Is Camera Ray'], a.inputs[1]); k.links.new(a.outputs[0], o.inputs[0])
    vl = bpy.context.view_layer; ls = vl.freestyle_settings.linesets[0] if vl.freestyle_settings.linesets else vl.freestyle_settings.linesets.new('lines'); ls.select_silhouette = ls.select_border = ls.select_contour = ls.select_material_boundary = True; ls.select_crease = False; ls.linestyle = ls.linestyle or bpy.data.linestyles.new('ink'); ls.linestyle.thickness = 1.6; ls.linestyle.color = (.02, .02, .02)
    for c in vl.layer_collection.children: c.exclude = c.name not in (first.name, 'room')
    tx = bpy.data.texts.new('READ ME'); tx.write(READ); tx.use_fake_user = True
    for l in (HERE / 'LICENSE-body-CC0.md',): t2 = bpy.data.texts.new('LICENCE CC0'); t2.write(l.read_text()); t2.use_fake_user = True
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(out).resolve()), compress=True, relative_remap=False); private(Path(out)); print('saved', out)


if __name__ == '__main__': main()
