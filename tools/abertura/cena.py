"""Peças da cena no Blender: materiais, malhas, texto e luz. No Blender, x é a direita da câmera, y é a profundidade e z é a altura."""
import bpy, math
import numpy as np

D, C = bpy.data, bpy.context
bl = lambda X: np.c_[X[:, 0], -X[:, 2], X[:, 1]]  # pessoa olha para -y, onde fica a câmera


def limpa(w, h, amostras):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = C.scene
    s.render.engine = 'CYCLES'
    s.cycles.device = 'CPU'
    s.cycles.samples = amostras
    s.cycles.use_adaptive_sampling = True
    s.cycles.adaptive_threshold = .04
    s.cycles.use_denoising = True
    s.cycles.denoiser = 'OPENIMAGEDENOISE'
    s.cycles.denoising_prefilter = 'FAST'
    s.cycles.max_bounces, s.cycles.diffuse_bounces, s.cycles.glossy_bounces, s.cycles.transparent_max_bounces = 4, 2, 2, 8
    s.cycles.transmission_bounces = 2
    s.cycles.sample_clamp_indirect = 3
    s.cycles.caustics_reflective = s.cycles.caustics_refractive = False
    s.render.use_persistent_data = True
    s.render.resolution_x, s.render.resolution_y = w, h
    s.render.image_settings.file_format = 'PNG'
    s.view_settings.view_transform = 'AgX'
    s.view_settings.look = 'AgX - Medium High Contrast'
    s.view_settings.exposure = -.3
    return s


class No:
    """atalho para montar um material"""
    def __init__(s, nome, **k):
        s.m = D.materials.new(nome)
        s.m.use_nodes = True
        s.t = s.m.node_tree
        s.p = next(n for n in s.t.nodes if n.type == 'BSDF_PRINCIPLED')
        for a, v in k.items():
            s.p.inputs[a.replace('_', ' ')].default_value = v

    def n(s, tipo, **k):
        o = s.t.nodes.new('ShaderNode' + tipo)
        for a, v in k.items():
            if hasattr(o, a): setattr(o, a, v)
            else: o.inputs[a.replace('_', ' ')].default_value = v
        return o

    def l(s, a, b):
        s.t.links.new(a, b)

    def cor(s, a):
        s.l(a, s.p.inputs['Base Color'])

    def relevo(s, a, f, d=.01):
        b = s.n('Bump', Strength=f, Distance=d)
        s.l(a, b.inputs['Height'])
        s.l(b.outputs[0], s.p.inputs['Normal'])


def liso(nome, cor, r=.6, **k):
    return No(nome, Base_Color=(*cor, 1), Roughness=r, **k).m


def brilho(nome, cor, f):
    return No(nome, Base_Color=(0, 0, 0, 1), Emission_Color=(*cor, 1), Emission_Strength=f).m


def de_pessoa(imagem):
    """materiais na ordem de Pessoa.mats"""
    r = []
    pele = No('pele', Roughness=.48, Subsurface_Weight=.12, Subsurface_Scale=.012, Coat_Weight=.12, Coat_Roughness=.35)
    pele.p.inputs['Subsurface Radius'].default_value = (1, .35, .2)
    a = pele.n('VertexColor', layer_name='cor')
    pele.cor(a.outputs[0]); r.append(pele.m)
    cam = No('camisa', Roughness=.75, Sheen_Weight=.25)
    o = cam.n('ObjectInfo'); cam.cor(o.outputs['Color'])
    w = cam.n('TexNoise', Scale=16., Detail=2.); c = cam.n('TexCoord'); cam.l(c.outputs['Object'], w.inputs['Vector']); cam.relevo(w.outputs[0], .35, .02); r.append(cam.m)
    for n, q, k in (('pano', .7, dict(Sheen_Weight=.2)), ('cabelo', .42, {}), ('tenis', .5, {}), ('olho', .08, {})):
        m = No(n, Roughness=q, **k); a = m.n('VertexColor', layer_name='cor'); m.cor(a.outputs[0])
        if n == 'cabelo':
            w = m.n('TexNoise', Scale=140., Detail=3.); c = m.n('TexCoord'); m.l(c.outputs['Object'], w.inputs['Vector']); m.relevo(w.outputs[0], .6, .01)
        r.append(m.m)
    metal = No('metal', Roughness=.22, Metallic=1.); a = metal.n('VertexColor', layer_name='cor'); metal.cor(a.outputs[0])
    m = No('numero', Roughness=.7)
    i = m.n('TexImage'); i.image = imagem; u = m.n('UVMap', uv_map='uv'); m.l(u.outputs[0], i.inputs[0]); m.cor(i.outputs[0]); r += [m.m, metal.m]
    return r


def malha(nome, V, F, mats=(), M=None, cor=None, uv=None, liso_=True):
    me = D.meshes.new(nome)
    F = np.asarray(F)
    me.vertices.add(len(V)); me.vertices.foreach_set('co', np.asarray(V, 'f4').ravel())
    k = F.shape[1]
    me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.astype('i4').ravel())
    me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, F.size, k, 'i4'))
    if M is not None: me.polygons.foreach_set('material_index', M.astype('i4'))
    for m in mats: me.materials.append(m)
    if cor is not None:
        a = me.attributes.new('cor', 'FLOAT_COLOR', 'POINT')
        a.data.foreach_set('color', np.c_[cor, np.ones(len(cor))].astype('f4').ravel())
    if uv is not None:
        a = me.uv_layers.new(name='uv')
        a.data.foreach_set('uv', np.asarray(uv, 'f4')[F.ravel()].ravel())
    me.update(calc_edges=True)
    me.polygons.foreach_set('use_smooth', np.full(len(F), liso_))
    return me


def obj(nome, me, loc=(0, 0, 0), rot=0., esc=1., cor=None):
    o = D.objects.new(nome, me)
    o.location = loc
    o.rotation_euler = rot if isinstance(rot, tuple) else (0, 0, rot)
    o.scale = esc if isinstance(esc, tuple) else (esc,) * 3
    if cor is not None: o.color = (*cor, 1)
    C.scene.collection.objects.link(o)
    return o


def pessoa(nome, p, mats, cor, X=None, **k):
    me = malha(nome, bl(p.V if X is None else X), p.F, mats, p.M, p.C, p.U)
    return obj(nome, me, cor=cor, **k)


def move(o, X):
    o.data.vertices.foreach_set('co', bl(X).astype('f4').ravel())
    o.data.update()


_CX = np.array([[x, y, z] for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)])
_CF = np.array([[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]])


def caixa(nome, x, y, z, w, d, h, mat, rot=0., canto=0.):
    """x, y no centro; z na base"""
    me = malha(nome, _CX * [w, d, h] + [0, 0, h / 2], _CF, [mat], liso_=False)
    o = obj(nome, me, (x, y, z), rot)
    if canto:
        b = o.modifiers.new('b', 'BEVEL'); b.width = canto; b.segments = 3
        me.polygons.foreach_set('use_smooth', np.ones(6, bool))
    return o


def torno(nome, perfil, mat, loc=(0, 0, 0), k=40, esc=1., rot=0.):
    """superfície de revolução: perfil = [(raio, altura), ...]"""
    p = np.array(perfil, float)
    a = np.arange(k) * 2 * np.pi / k
    V = np.array([[r * np.cos(t), r * np.sin(t), h] for r, h in p for t in a])
    F = np.array([[i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j] for i in range(len(p) - 1) for j in range(k)])
    return obj(nome, malha(nome, V, F, [mat]), loc, rot, esc)


def tubo(nome, pts, r, mat, ciclo=False):
    c = D.curves.new(nome, 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r; c.bevel_resolution = 3
    s = c.splines.new('POLY'); s.points.add(len(pts) - 1); s.use_cyclic_u = ciclo
    s.points.foreach_set('co', np.c_[np.array(pts, float), np.ones(len(pts))].ravel())
    c.materials.append(mat)
    o = D.objects.new(nome, c); C.scene.collection.objects.link(o)
    return o


def texto(t, fonte, tam, mat, loc, rot=(math.pi / 2, 0, 0), fundo=.01, esp=1.):
    c = D.curves.new(t, 'FONT'); c.body = t; c.font = fonte; c.size = tam; c.extrude = fundo
    c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.space_character = esp
    c.materials.append(mat)
    o = D.objects.new(t, c); o.location = loc; o.rotation_euler = rot
    C.scene.collection.objects.link(o)
    return o


def camera(loc, alvo, lente):
    c = D.cameras.new('cam'); o = D.objects.new('cam', c); C.scene.collection.objects.link(o)
    c.sensor_fit = 'VERTICAL'; c.sensor_height = 36; c.lens = lente
    C.scene.camera = o
    mira(o, loc, alvo)
    return o


def mira(o, loc, alvo, rola=0.):
    from mathutils import Vector
    o.location = loc
    q = (Vector(alvo) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    q.z += 0
    o.rotation_euler = q


def ceu(elev, azim, forca, sol=1.):
    w = D.worlds.new('ceu'); C.scene.world = w; w.use_nodes = True
    t = w.node_tree
    s = t.nodes.new('ShaderNodeTexSky')
    tipos = [i.identifier for i in s.bl_rna.properties['sky_type'].enum_items]
    s.sky_type = 'MULTIPLE_SCATTERING' if 'MULTIPLE_SCATTERING' in tipos else tipos[-1]
    s.sun_elevation, s.sun_rotation = math.radians(elev), math.radians(azim)
    s.sun_intensity, s.sun_size = sol, math.radians(1.5)
    bg = next(n for n in t.nodes if n.type == 'BACKGROUND')
    t.links.new(s.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = forca
    return s
