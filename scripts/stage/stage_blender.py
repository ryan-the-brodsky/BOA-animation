"""Runs inside Blender (stage.py starts it): exact light and shadow by tracing rays. blender -b --factory-startup -P stage_blender.py -- FOLDER"""
import json, math, sys
from pathlib import Path
import bpy, numpy as np
from mathutils import Matrix, Vector
import OpenImageIO as oiio

folder = Path(sys.argv[sys.argv.index('--') + 1]); job = json.loads((folder / 'job.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.engine = 'CYCLES'; c = s.cycles
s.world = bpy.data.worlds.new('dark'); s.world.use_nodes = True
for n in s.world.node_tree.nodes:
    if n.type == 'BACKGROUND': n.inputs[0].default_value = (0, 0, 0, 1)
c.device = 'CPU'; c.samples = 1; c.use_adaptive_sampling = False; c.use_denoising = False; c.max_bounces = 0; c.pixel_filter_type = 'BOX'; c.filter_width = .01
s.render.use_persistent_data = True; s.render.threads_mode = 'FIXED'; s.render.threads = job.get('threads', 3); s.render.film_transparent = True
if hasattr(s.render.image_settings, 'media_type'): s.render.image_settings.media_type = 'MULTI_LAYER_IMAGE'
s.render.image_settings.file_format = 'OPEN_EXR_MULTILAYER'; s.render.image_settings.color_depth = '32'; s.render.image_settings.exr_codec = 'NONE'
vl = s.view_layers[0]; vl.use_pass_z = True; vl.use_pass_diffuse_direct = True; a = vl.aovs.add(); a.name = 'owner'; a.type = 'VALUE'
m = bpy.data.materials.new('clay'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
o = nt.nodes.new('ShaderNodeOutputMaterial'); d = nt.nodes.new('ShaderNodeBsdfDiffuse'); d.inputs[0].default_value = (1, 1, 1, 1); nt.links.new(d.outputs[0], o.inputs[0])
at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'owner'; ao = nt.nodes.new('ShaderNodeOutputAOV'); ao.aov_name = 'owner'; nt.links.new(at.outputs['Fac'], ao.inputs['Value'])


def mesh(name, V, T, own, smooth):
    me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype('f4').ravel()); me.loops.add(T.size); me.loops.foreach_set('vertex_index', T.astype('i4').ravel())
    me.polygons.add(len(T)); me.polygons.foreach_set('loop_start', np.arange(len(T), dtype='i4') * 3); me.polygons.foreach_set('use_smooth', np.full(len(T), smooth)); me.update(calc_edges=True)
    q = me.attributes.new('owner', 'FLOAT', 'FACE'); q.data.foreach_set('value', own.astype('f4')); me.materials.append(m); ob = bpy.data.objects.new(name, me); s.collection.objects.link(ob); return ob


def geometry(z):
    V, T, O, cast = z['V'], z['T'], z['O'], z['cast']; made = []
    for k in np.unique(np.where(O >= 100, 100 + (O - 100) // 32, O)):
        f = (np.where(O >= 100, 100 + (O - 100) // 32, O) == k); ix, inv = np.unique(T[f], return_inverse=True); ob = mesh('o%d' % k, V[ix], inv.reshape(-1, 3), O[f], bool(k >= 100)); made.append(ob)
        ob.visible_shadow = bool(cast[ix].any())
        if k >= 100: ob.shadow_terminator_geometry_offset = .15
    return made


L = job['light']; ld = bpy.data.lights.new('light', 'SUN' if 'sun' in L else 'POINT'); lo = bpy.data.objects.new('light', ld); s.collection.objects.link(lo)
if 'sun' in L: ld.energy = math.pi; ld.angle = 0; lo.rotation_euler = Vector(L['sun']).to_track_quat('-Z', 'Y').to_euler()
else: ld.energy = 4 * math.pi ** 2; ld.shadow_soft_size = 0; lo.location = L['lamp']
ld.use_shadow = job.get('shadows', True)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); s.collection.objects.link(cam); s.camera = cam; old = []
for g, cams in job['shots']:
    if g is not None:
        for ob in old: me = ob.data; bpy.data.objects.remove(ob); bpy.data.meshes.remove(me)
        old = geometry(np.load(folder / g))
    for q in cams:
        r, u, f = (Vector(q[k]) for k in ('right', 'up', 'fwd')); cam.matrix_world = Matrix(((r[0], u[0], -f[0], q['at'][0]), (r[1], u[1], -f[1], q['at'][1]), (r[2], u[2], -f[2], q['at'][2]), (0, 0, 0, 1)))
        cd = cam.data; cd.clip_start = .03; cd.clip_end = 9000; cd.sensor_fit = 'HORIZONTAL'
        if q['ortho']: cd.type = 'ORTHO'; cd.ortho_scale = q['W'] / q['f'] 
        else: cd.type = 'PERSP'; cd.sensor_width = 36; cd.lens = 36 * q['f'] / q['W']
        W, H = q['W'], q['H']; s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = W, H, 100; s.render.filepath = str(folder / 'shot.exr'); n = max(1, round(W * H / 480000)); cut = [round(H * i / n) for i in range(n + 1)]
        whole = dict(owner=np.full((H, W), -1, 'i2'), far=np.full((H, W), np.inf, 'f4'), lit=np.zeros((H, W), 'f4'))
        for y0, y1 in zip(cut[:-1], cut[1:]):                         # in strips, a large picture at once needs more than a gigabyte
            s.render.use_border = s.render.use_crop_to_border = n > 1; s.render.border_min_x, s.render.border_max_x, s.render.border_min_y, s.render.border_max_y = 0, 1, (H - y1 + .25) / H, (H - y0 + .25) / H; bpy.ops.render.render(write_still=True)
            im = oiio.ImageInput.open(str(folder / 'shot.exr')); out = {}; sub = 0
            while im.seek_subimage(sub, 0):
                sp = im.spec(); px = im.read_image(sub, 0, 0, sp.nchannels, 'float')
                for i, name in enumerate(sp.channelnames):
                    l = name.lower()
                    if l.endswith(('depth.z', 'depth.v', 'depth.x')): out['far'] = px[..., i]
                    elif 'diffdir' in l.replace(' ', '').replace('diffusedirect', 'diffdir') and l.endswith('.r'): out['lit'] = px[..., i]
                    elif 'owner' in l: out['owner'] = px[..., i]
                    elif l.endswith('combined.a'): out['alpha'] = px[..., i]
                sub += 1
            im.close()
            if len(out) < 4: raise SystemExit('channels: %s' % sorted(out))
            if out['far'].shape != (y1 - y0, W): raise SystemExit('a strip of %s and not of %s' % (out['far'].shape, (y1 - y0, W)))
            hit = out['alpha'] > .5; lit = out['lit']
            if 'lamp' in L:                                           # a lamp gets weaker with the distance, a drawing's light does not
                z = np.where(hit, out['far'], 1); k = 1 / q['f'] if q['ortho'] else z / q['f']; x = (np.arange(W) + .5 - W / 2)[None] * k; y = (H / 2 - np.arange(y0, y1) - .5)[:, None] * k
                P = np.array(q['at']) + x[..., None] * np.array(q['right']) + y[..., None] * np.array(q['up']) + z[..., None] * np.array(q['fwd']); lit = lit * ((P - np.array(L['lamp'])) ** 2).sum(-1)
            whole['owner'][y0:y1] = np.where(hit, np.round(out['owner']), -1); whole['far'][y0:y1] = np.where(hit, out['far'], np.inf); whole['lit'][y0:y1] = lit
        np.savez(folder / q['file'], **whole)
print('STAGE DONE')
