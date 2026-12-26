"""Pessoas em 3D da abertura (Ciclo 490): corpo do MakeHuman/MPFB2 (CC0 1.0, docs/licencas/MakeHuman-CC0.txt), com roupa, tênis,
cabelo, número de peito e poses calculadas aqui. Medidas em metros, y para cima e z para a frente; usado por gen_abertura.py."""
import gzip, json
import numpy as np

UN = lambda v: v / np.linalg.norm(v, axis=-1, keepdims=True)
sm = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))


class Base:
    def __init__(s, pasta):
        s.d = pasta.rstrip('/') + '/'
        V, s.f, g = [], {}, ''
        s.jv = {}
        for l in open(s.d + '3dobjs/base.obj'):
            if l.startswith('v '):
                V.append([float(x) for x in l.split()[1:4]])
            elif l.startswith('g '):
                g = l.split()[1]
            elif l.startswith('f '):
                q = [int(x.split('/')[0]) - 1 for x in l.split()[1:]]
                if g.startswith('joint'):
                    s.jv.setdefault(g, set()).update(q)
                else:
                    s.f.setdefault(g, []).append(q[:3])
                    if len(q) == 4:
                        s.f[g].append([q[0], q[2], q[3]])
        s.V = np.array(V)
        s.f = {k: np.array(v) for k, v in s.f.items()}
        r = json.load(open(s.d + 'rigs/standard/rig.game_engine.json'))
        s.rig = r.get('bones', r)
        s.B = []
        todo = [b for b in s.rig if b != 'Root']
        while todo:  # pais antes dos filhos
            for b in todo[:]:
                if s.rig[b]['parent'] in s.B or s.rig[b]['parent'] in ('Root', ''):
                    s.B.append(b)
                    todo.remove(b)
        s.i = {b: k for k, b in enumerate(s.B)}
        s.pai = [s.i.get(s.rig[b]['parent'], -1) for b in s.B]
        s.W = np.zeros((len(V), len(s.B)))
        for b, l in json.load(open(s.d + 'rigs/standard/weights.game_engine.json'))['weights'].items():
            for i, w in l:
                s.W[i, s.i.get(b, 0)] += w
        t = s.W.sum(1, keepdims=True)
        s.W = np.where(t > 0, s.W / np.maximum(t, 1e-9), np.eye(len(s.B))[0])
        s.alvo = {}

    def tgt(s, n):
        if n not in s.alvo:
            o = np.zeros_like(s.V)
            for l in gzip.open(s.d + 'targets/' + n + '.target.gz', 'rt'):
                p = l.split()
                if len(p) == 4 and p[0] != '#':
                    o[int(p[0])] = [float(x) for x in p[1:]]
            s.alvo[n] = o
        return s.alvo[n]

    def junta(s, P, j):
        ix = list(s.jv[j['cube_name']]) if j['strategy'] == 'CUBE' else [j['vertex_index']] if j['strategy'] == 'VERTEX' else j['vertex_indices']
        return P[ix].mean(0)


def normais(V, F):
    n = np.zeros_like(V)
    c = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    for k in range(3):
        np.add.at(n, F[:, k], c)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


class Malha:
    """Triângulos com os dados por vértice (posição, normal, pesos); corta() recorta na linha em que o campo muda de sinal."""
    def __init__(s, V, N, W, F):
        u, iv = np.unique(F, return_inverse=True)
        s.V, s.N, s.W, s.F = V[u], N[u], W[u], iv.reshape(-1, 3)

    def corta(s, campo):
        f = campo(s.V, s.W)
        V, N, W, F, mapa = [s.V], [s.N], [s.W], [], {}
        n = len(s.V)

        def meio(a, b):
            nonlocal n
            k = (min(a, b), max(a, b))
            if k not in mapa:
                t = f[a] / (f[a] - f[b])
                for L, X in ((V, s.V), (N, s.N), (W, s.W)):
                    L.append((X[a] * (1 - t) + X[b] * t)[None])
                mapa[k] = n
                n += 1
            return mapa[k]
        pos = f[s.F] > 0
        q = pos.sum(1)
        F.append(s.F[q == 3])
        ex = []
        for t, p in zip(s.F[(q > 0) & (q < 3)], pos[(q > 0) & (q < 3)]):
            um = p.sum() == 1
            k = int(np.argmax(p if um else ~p))
            a, b, c = t[k], t[(k + 1) % 3], t[(k + 2) % 3]
            ab, ac = meio(a, b), meio(a, c)
            ex += [[a, ab, ac]] if um else [[ab, b, c], [ab, c, ac]]
        if ex:
            F.append(np.array(ex))
        V, N, W, F = (np.concatenate(z) for z in (V, N, W, F))
        return Malha(V, N, W, F)


PELE = [(.62, .37, .26), (.52, .30, .195), (.47, .27, .165), (.27, .145, .085), (.155, .082, .052), (.58, .36, .23)]
CABELO = [(.012, .010, .009), (.045, .024, .013), (.12, .060, .026), (.33, .19, .075), (.16, .045, .018)]


class Pessoa:
    """partes: lista de (malha pronta em repouso, material, cor por vértice). O material é pele, camisa, pano, cabelo, tenis, olho ou numero."""
    def __init__(s, base, sexo='male', etnia=(0, 0, 1), pele=0, cabelo=0, corte='curto', camisa='regata', calcao=(.02, .02, .03), comp=.55,
                 tenis=(.8, 1, .1), altura=1.75, forca=.5, magro=.5, sorriso=0., barba=0., bone=None, numero=None, meia=(.9, .9, .9), roupa='corrida', semente=0, medalha=None):
        rnd = np.random.default_rng(semente)
        b = s.base = base
        P = b.V.copy()
        md = 'macrodetails/'
        for e, w in zip(('african', 'asian', 'caucasian'), etnia):
            if w:
                P += b.tgt(f'{md}{e}-{sexo}-young') * w
        for m, wm in (('averagemuscle', 1 - forca), ('maxmuscle', forca)):
            for g, wg in (('averageweight', 1 - magro), ('minweight', magro)):
                P += b.tgt(f'{md}universal-{sexo}-young-{m}-{g}') * wm * wg
        et = ('african', 'asian', 'caucasian')[int(np.argmax(etnia))]
        if sorriso:
            for n, w in (('mouth-corner-puller', 1), ('mouth-open', .18), ('mouth-elevation', .3), ('eye-left-opened-up', .3), ('eye-right-opened-up', .3)):
                P += b.tgt(f'expression/units/{et}/{n}') * w * sorriso
        for n in ('head/head-oval', 'head/head-square', 'nose/nose-hump-incr', 'chin/chin-width-incr', 'head/head-round'):
            try:
                P += b.tgt(n) * rnd.uniform(0, .5)
            except FileNotFoundError:
                pass
        corpo = b.f['body']
        y = P[np.unique(corpo)][:, 1]
        k = altura / (y.max() - y.min())
        P = (P - [0, y.min(), 0]) * k
        s.J = np.array([b.junta(P, b.rig[n]['head']) for n in b.B])
        s.T = np.array([b.junta(P, b.rig[n]['tail']) for n in b.B])
        off = np.array([0, 0, s.J[b.i['pelvis']][2]])
        P -= off; s.J -= off; s.T -= off
        J = lambda n: s.J[b.i[n]]
        s.altura = altura
        N = normais(P, corpo)
        esc = altura / 1.75
        iA = [b.i[n + l] for l in ('_l', '_r') for n in ('upperarm', 'lowerarm', 'hand')] + [b.i[n] for n in b.B if n[:4] in ('thum', 'inde', 'midd', 'ring', 'pink')]
        iM = [b.i[n + l] for l in ('_l', '_r') for n in ('lowerarm', 'hand')]
        iC = b.i['head']
        iP = [b.i[n + l] for l in ('_l', '_r') for n in ('foot', 'ball')]
        sh, el, hip, kn, nk, an = J('upperarm_l'), J('lowerarm_l'), J('thigh_l'), J('calf_l'), J('neck_01'), J('foot_l')
        pv = J('pelvis')
        olho = P[np.unique(b.f['helper-l-eye'])].mean(0)
        ax = UN(el - sh)
        braco = lambda W: W[:, iA].sum(1)

        def f_camisa(V, W):
            wa = braco(W)
            q = V * [1, 1, 1]
            q[:, 0] = np.abs(q[:, 0])
            t = (q - sh) @ ax
            if camisa == 'manga':
                m = np.where(wa > .05, .52 * np.linalg.norm(el - sh) - t, .2)
            else:  # regata: cava no ombro
                m = np.minimum(sh[0] * (.80 if sexo == 'male' else .74) - q[:, 0] + np.clip(sh[1] - .10 * esc - q[:, 1], 0, .3) * 1.4, (.42 - wa) * .2)
            g = np.linalg.norm((V - [0, nk[1] + .035 * esc, nk[2] + .045 * esc]) * [1, .85, 1], axis=1) - .098 * esc
            h = V[:, 1] - (hip[1] - (.035 if sexo == 'male' else -.03) * esc)
            return np.minimum(np.minimum(m, g), np.minimum(h, nk[1] + .03 * esc - V[:, 1]))
        barra = kn[1] + (hip[1] - kn[1]) * (1 - comp)
        f_calcao = lambda V, W: np.minimum(np.minimum(pv[1] + .075 * esc - V[:, 1], V[:, 1] - barra), (.4 - braco(W)) * .2)
        topo = an[1] + .012 * esc
        f_pe = lambda V, W: np.minimum(topo - V[:, 1], (W[:, iP].sum(1) - .2) * .1)
        s.partes = []
        # roupa: recorte da malha auxiliar do MakeHuman, afastada do corpo
        colada = b.f['helper-tights']
        NT = normais(P, colada)
        T = Malha(P, NT, b.W, colada)

        def solta(m, a, extra):
            m.V = m.V + m.N * (a + extra(m.V))[:, None]
            return m
        c = solta(T.corta(f_camisa), .007, lambda V: .016 * sm(sh[1] - .15 * esc, hip[1], V[:, 1]) + .004 * np.sin(V[:, 1] * 55 + V[:, 0] * 30) * sm(sh[1] - .1, hip[1] + .05, V[:, 1]))
        s.partes.append((c, 'camisa', np.ones(3)))
        if numero is not None:
            y0, y1 = nk[1] - .36 * esc, nk[1] - .215 * esc
            m = Malha(c.V, c.N, c.W, c.F[(c.N[c.F].mean(1)[:, 2] > .2) & (c.V[c.F].mean(1)[:, 2] > pv[2])])
            m = m.corta(lambda V, W: np.minimum(.095 * esc - np.abs(V[:, 0]), np.minimum(V[:, 1] - y0, y1 - V[:, 1])))
            m.V = m.V + m.N * .004
            m.uv = np.c_[(m.V[:, 0] + .1 * esc) / (.2 * esc), (m.V[:, 1] - y0) / (y1 - y0)]
            s.partes.append((m, 'numero', np.ones(3)))
        fl = (.028 if sexo == 'male' else .012) if roupa == 'corrida' else .012
        if medalha is not None:  # fita em V no peito e disco na ponta
            fr = c.V[c.N[:, 2] > 0]
            z = lambda x, y: fr[np.argsort((fr[:, 0] - x) ** 2 + (fr[:, 1] - y) ** 2)[:6], 2].max() + .012
            pt = np.array([0, nk[1] - .235 * esc])
            pr = lambda V, F: Malha(np.array(V), normais(np.array(V), np.array(F)), np.eye(len(b.B))[[b.i['spine_03']]].repeat(len(V), 0), np.array(F))
            for sg in (1, -1):
                V, F = [], []
                for i in range(12):
                    q = np.array([sg * .078 * esc, nk[1] + .012 * esc]) * (1 - i / 11) + pt * i / 11
                    for e in (-.011, .011):
                        V.append([q[0] + e, q[1] + e * .3 * sg, z(q[0], q[1])])
                    if i:
                        k = 2 * i
                        F += [[k - 2, k - 1, k], [k - 1, k + 1, k]]
                s.partes.append((pr(V, F), 'pano', np.array([.30, .05, .85])))
            c0 = np.array([0, pt[1] - .035, z(0, pt[1] - .035) + .006])
            V, F, n = [c0 + [0, 0, .008]], [], 28
            for r, zz in ((.030, .008), (.033, .011), (.043, .011), (.045, .004), (.045, -.004)):
                V += [c0 + [r * np.cos(a), r * np.sin(a), zz] for a in np.arange(n) * 2 * np.pi / n]
            F += [[0, 1 + j, 1 + (j + 1) % n] for j in range(n)]
            for i in range(4):
                for j in range(n):
                    p, q = 1 + i * n + j, 1 + i * n + (j + 1) % n
                    F += [[p, p + n, q], [q, p + n, q + n]]
            s.partes.append((pr(V, F), 'metal', np.array(medalha)))
        cal = solta(T.corta(f_calcao), .006, lambda V: fl * sm(hip[1] + .02, barra, V[:, 1]) * esc)
        s.partes.append((cal, 'pano', np.array(calcao)))
        # corpo, sem o que a roupa e o tênis escondem
        cp = Malha(P, N, b.W, corpo)
        cp = cp.corta(lambda V, W: .012 - f_camisa(V, W)).corta(lambda V, W: .012 - f_calcao(V, W)).corta(lambda V, W: .006 - f_pe(V, W))
        V = cp.V
        cor = np.tile(np.array(PELE[pele]), (len(V), 1)) * (1 + .05 * np.sin(V * 23).sum(1)[:, None] / 3)
        cb = np.array(CABELO[cabelo])
        lab = np.array(PELE[pele]) * [.86, .55, .55]
        cara = V[:, 2] > olho[2] - .03
        boca = (olho[1] - .067 * esc)
        q = np.sqrt((V[:, 0] / .024) ** 2 + ((V[:, 1] - boca) / .0085) ** 2) if sexo == 'female' else np.sqrt((V[:, 0] / .024) ** 2 + ((V[:, 1] - boca) / .007) ** 2)
        cor += (lab - cor) * ((1 - sm(.7, 1.15, q)) * cara * .8)[:, None]
        xo = np.abs(V[:, 0]) - olho[0]
        arco = olho[1] + (.0205 - 6.5 * (xo - .003) ** 2) * esc
        so = (1 - sm(.6, 1.2, np.abs(V[:, 1] - arco) / .0042)) * (1 - sm(.8, 1.05, np.abs(xo) / .0215)) * cara
        cor += (cb * .8 - cor) * (so * .85)[:, None]
        if barba:
            fb = sm(boca + .018, boca + .004, V[:, 1]) * sm(nk[1] + .055, nk[1] + .075, V[:, 1]) * (cp.W[:, iC] > .3) * sm(J('head')[2] - .02, J('head')[2] + .02, V[:, 2]) * sm(.9, 1.3, q)
            cor += (cb - cor) * (fb * barba)[:, None]
        me = (1 - sm(topo + .045, topo + .05, V[:, 1])) * (cp.W[:, iA].sum(1) < .01)
        cor += (np.array(meia) - cor) * me[:, None]
        s.partes.append((cp, 'pele', cor))
        for l in 'lr':
            e = Malha(P, normais(P, b.f[f'helper-{l}-eye']), b.W, b.f[f'helper-{l}-eye'])
            ctr = e.V.mean(0)
            r = np.linalg.norm((e.V - ctr)[:, :2], axis=1)
            fr = e.V[:, 2] > ctr[2]
            e.W = np.eye(len(b.B))[[iC]].repeat(len(e.V), 0)
            s.partes.append((e, 'olho', np.where(((r < .0062) & fr)[:, None], np.array([.03, .016, .01]), np.array([.75, .73, .70]))))
        if sorriso:
            d = b.f['helper-upper-teeth']
            s.partes.append((Malha(P, normais(P, d), np.eye(len(b.B))[[iC]].repeat(len(P), 0), d), 'olho', np.array([.8, .78, .72])))
        # cabelo: couro cabeludo afastado, com linha de implantação
        cab = Malha(P, N, b.W, corpo)
        cc = np.array([0, olho[1], J('head')[2] + .005])
        xs = np.radians([0, 40, 62, 78, 92, 112, 126, 180])
        ys = np.array([.066, .060, .040, .010, .034, .030, -.035, -.075]) * esc

        def f_cab(V, W):
            a = np.arctan2(np.abs(V[:, 0]), V[:, 2] - cc[2])
            return np.minimum(V[:, 1] - olho[1] - np.interp(a, xs, ys), (W[:, iC] - .3) * .2)
        esp = {'raspado': .003, 'curto': .011, 'volumoso': .024, 'preso': .008}[corte]
        if corte != 'raspado' or bone is None:
            h = cab.corta(f_cab)
            fv = f_cab(h.V, h.W)
            rug = np.sin(h.V[:, 0] * 190 + 3) * np.sin(h.V[:, 1] * 170) * np.sin(h.V[:, 2] * 180)
            h.V = h.V + h.N * ((esp * (.35 + .65 * sm(0, .035, fv)) + esp * .22 * rug)[:, None])
            s.partes.append((h, 'cabelo', cb))
        if corte == 'preso':  # rabo de cavalo
            s.partes.append((s.rabo(np.array([0, olho[1] + .045 * esc, cc[2] - .098 * esc]), esc, iC), 'cabelo', cb))
        if bone is not None:
            fbo = lambda V, W: np.minimum(V[:, 1] - olho[1] - np.interp(np.arctan2(np.abs(V[:, 0]), V[:, 2] - cc[2]), [0, 1.6, 3.2], [.048 * esc, .040 * esc, .012 * esc]), (W[:, iC] - .3) * .2)
            h = cab.corta(fbo)
            h.V = h.V + h.N * (.017 if corte != 'raspado' else .011)
            s.partes.append((h, 'pano', np.array(bone)))
            s.partes.append((s.aba(olho, cc, esc, iC), 'pano', np.array(bone) * .8))
        # tênis: casca em volta do pé, com solado claro
        for l in 'lr':
            s.partes += s.calcado(P, corpo, l, topo, np.array(tenis))
        # tudo em uma malha só
        Vs, Ws, Fs, Cs, Us, Ms, n = [], [], [], [], [], [], 0
        s.mats = ['pele', 'camisa', 'pano', 'cabelo', 'tenis', 'olho', 'numero', 'metal']
        for m, mat, c in s.partes:
            Vs.append(m.V); Ws.append(m.W); Fs.append(m.F + n)
            Cs.append(np.broadcast_to(c, (len(m.V), 3)))
            Us.append(getattr(m, 'uv', np.zeros((len(m.V), 2))))
            Ms.append(np.full(len(m.F), s.mats.index(mat)))
            n += len(m.V)
        s.V, s.W, s.F, s.C, s.U, s.M = (np.concatenate(z) for z in (Vs, Ws, Fs, Cs, Us, Ms))
        ix = np.argsort(-s.W, 1)[:, :5]
        w = np.take_along_axis(s.W, ix, 1)
        s.wi, s.ww = ix, w / w.sum(1, keepdims=True)
        s.W = None

    def rigido(s, V, F, osso):
        N = normais(V, F)
        return Malha(V, N, np.eye(len(s.base.B))[[osso]].repeat(len(V), 0), F)

    def rabo(s, o, esc, osso):
        V, F, n, k = [], [], 9, 10
        for i in range(n):
            t = i / (n - 1)
            c = o + np.array([0, .012 - .17 * t ** 1.3, -.02 - .06 * np.sin(t * 2.2)]) * esc
            r = (.008 + .026 * np.sin(np.pi * min(1, t * 1.05 + .12)) ** .8) * esc
            V += [c + r * np.array([np.cos(a), .25 * np.sin(a), np.sin(a)]) for a in np.arange(k) * 2 * np.pi / k]
        for i in range(n - 1):
            for j in range(k):
                a, b, c, d = i * k + j, i * k + (j + 1) % k, (i + 1) * k + j, (i + 1) * k + (j + 1) % k
                F += [[a, b, c], [b, d, c]]
        return s.rigido(np.array(V), np.array(F), osso)

    def aba(s, olho, cc, esc, osso):
        V, F, k = [], [], 13
        for i, a in enumerate(np.linspace(-1.05, 1.05, k)):
            for r, y in ((.085, .052), (.105 + .062 * np.cos(a) ** .8, .044 - .012 * np.sin(a) ** 2)):
                for e in (0, .004):
                    V.append([np.sin(a) * min(r, .098) * esc * .86, olho[1] + (y + e) * esc, cc[2] + np.cos(a) * r * esc * 1.06])
        for i in range(k - 1):
            a, b = i * 4, i * 4 + 4
            for p, q in ((0, 2), (3, 1), (2, 3)):
                F += [[a + p, a + q, b + p], [a + q, b + q, b + p]]
        return s.rigido(np.array(V), np.array(F), osso)

    def calcado(s, P, corpo, l, topo, cor):
        from scipy.spatial import ConvexHull
        b = s.base
        ip = [b.i['foot_' + l], b.i['ball_' + l]]
        u = np.unique(corpo)
        q = P[u][(b.W[u][:, ip].sum(1) > .5) & (P[u][:, 1] < topo + .012)]
        c = q.mean(0)
        o = []
        # seções ao longo do pé: cada uma é um contorno arredondado; a ponta fecha como a de um tênis
        z0, z1 = q[:, 2].min() - .010, q[:, 2].max() + .010
        n, k = 18, 20
        V = []
        for i in range(n):
            t = i / (n - 1)
            z = z0 + (z1 - z0) * (.5 - .5 * np.cos(np.pi * t))
            p = q[np.abs(q[:, 2] - np.clip(z, z0 + .022, z1 - .022)) < .016]
            x0, x1, h = p[:, 0].min() - .008, p[:, 0].max() + .008, p[:, 1].max() + .008
            f = np.sqrt(np.clip(1 - np.clip(abs(2 * t - 1) - .72, 0, 1) ** 2 / .28 ** 2, .02, 1))
            mx, rx = (x0 + x1) / 2, (x1 - x0) / 2 * (.35 + .65 * f)
            h = .022 + (h - .022) * (.45 + .55 * f)
            sobe = .016 * sm(.8, 1, t) + .006 * sm(.12, 0, t)
            for a in np.arange(k) * 2 * np.pi / k:
                ca, sa = np.cos(a), np.sin(a)
                V.append([mx + rx * np.sign(ca) * abs(ca) ** .6, -.012 + sobe + (h - sobe + .012) * (.5 + .5 * np.sign(sa) * abs(sa) ** .55), z])
        F = []
        for i in range(n - 1):
            for j in range(k):
                a, d, e, g = i * k + j, i * k + (j + 1) % k, (i + 1) * k + j, (i + 1) * k + (j + 1) % k
                F += [[a, e, d], [d, e, g]]
        for i, inv in ((0, 0), (n - 1, 1)):
            V.append(np.mean(V[i * k:i * k + k], 0))
            F += [[len(V) - 1, i * k + (j + inv) % k, i * k + (j + 1 - inv) % k] for j in range(k)]
        m = s.rigido(np.array(V), np.array(F), ip[0])
        m.W = np.zeros_like(m.W)
        w = sm(-.01, .02, m.V[:, 2] - s.J[ip[1]][2])
        m.W[:, ip[0]], m.W[:, ip[1]] = 1 - w, w
        sola = lambda V, W: .016 + .10 * np.clip(.02 - (V[:, 2] - z0), 0, .1) - V[:, 1]
        return [(m.corta(sola), 'tenis', np.array([.85, .85, .83])), (m.corta(lambda V, W: -sola(V, W)), 'tenis', cor)]

    # ---- poses ----
    def pose(s, a, raiz=(0, 0, 0), giro=0.):
        """a: ângulos em graus. Pernas e braços por direção; devolve os vértices na pose, com o pé mais baixo no chão somado a raiz."""
        b, J = s.base, s.J
        n = len(b.B)
        R = np.tile(np.eye(3), (n, 1, 1))
        rad = np.radians
        rx = lambda t: np.array([[1, 0, 0], [0, np.cos(t), -np.sin(t)], [0, np.sin(t), np.cos(t)]])
        ry = lambda t: np.array([[np.cos(t), 0, np.sin(t)], [0, 1, 0], [-np.sin(t), 0, np.cos(t)]])
        rz = lambda t: np.array([[np.cos(t), -np.sin(t), 0], [np.sin(t), np.cos(t), 0], [0, 0, 1]])

        def entre(u, v):
            u, v = UN(u), UN(v)
            c, k = u @ v, np.cross(u, v)
            K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
            return np.eye(3) + K + K @ K / (1 + c) if c > -.9999 else np.diag([1., -1, -1])
        dirr = lambda th, lat, sg: np.array([sg * np.sin(rad(lat)), -np.cos(rad(th)) * np.cos(rad(lat)), np.sin(rad(th)) * np.cos(rad(lat))])
        inc, tor, pel = a.get('inc', 0), a.get('tor', 0), a.get('pel', 0)
        for k, nm in enumerate(b.B):
            p = b.pai[k]
            Rp = R[p] if p >= 0 else np.eye(3)
            l, sg = nm[-1], (1 if nm[-1] == 'l' else -1)
            fim = lambda q: J[b.i[q + '_' + l]] - J[k]
            if nm == 'pelvis':
                R[k] = ry(rad(pel)) @ rx(rad(inc * .5))
            elif nm.startswith('spine'):
                f = int(nm[-1]) / 3
                R[k] = ry(rad(pel + (tor - pel) * f)) @ rx(rad(inc * (.5 + .5 * f)))
            elif nm == 'neck_01':
                R[k] = ry(rad(tor * .4 + a.get('olha', 0) * .5)) @ rx(rad(inc * .5 + a.get('cab', 0) * .5))
            elif nm == 'head':
                R[k] = ry(rad(a.get('olha', 0))) @ rx(rad(a.get('cab', 0))) @ rz(rad(a.get('tomba', 0)))
            elif nm.startswith('clavicle'):
                R[k] = Rp @ rz(rad(sg * a.get('omb' + l, 0)))
            elif nm.startswith('thigh'):
                R[k] = entre(Rp @ fim('calf'), dirr(a['cx' + l], a.get('ab' + l, 2), sg)) @ Rp
            elif nm.startswith('calf'):
                R[k] = entre(Rp @ fim('foot'), dirr(a['cx' + l] - a['jo' + l], a.get('ab' + l, 2) * .3, sg)) @ Rp
            elif nm.startswith('foot'):
                R[k] = ry(rad(sg * a.get('pe', 6))) @ rx(rad(-(a['cx' + l] - a['jo' + l] + a.get('to' + l, 0))))
            elif nm.startswith('ball'):
                R[k] = Rp @ rx(rad(-a.get('de' + l, 0)))
            elif nm.startswith('upperarm'):
                d = a['br' + l] if isinstance(a['br' + l], (tuple, list, np.ndarray)) else Rp @ dirr(a['br' + l], a.get('ba' + l, 12), sg)
                R[k] = entre(Rp @ fim('lowerarm'), np.array(d, float)) @ Rp
                R[k] = s.torce(R[k] @ fim('lowerarm'), a.get('tw' + l, 0) * sg) @ R[k]
            elif nm.startswith('lowerarm'):
                d = a['an' + l]
                d = Rp @ dirr(0, 0, 1) if d is None else np.array(d, float) if isinstance(d, (tuple, list, np.ndarray)) else ry(rad(tor)) @ dirr(d, a.get('fe' + l, -18), sg)
                R[k] = entre(Rp @ fim('hand'), d) @ Rp
                R[k] = s.torce(R[k] @ fim('hand'), a.get('ta' + l, 0) * sg) @ R[k]
            elif nm[:3] in ('ind', 'mid', 'rin', 'pin', 'thu'):
                f = a.get('punho' + l, a.get('punho', .8))
                h = b.i['hand_' + l]
                d = UN(J[b.i['middle_01_' + l]] - J[h])
                e = UN(J[b.i['index_01_' + l]] - J[b.i['pinky_01_' + l]])
                if nm[:3] == 'thu':
                    R[k] = Rp @ s.giro(e, -sg * f * .5) if nm[6:8] == '01' else Rp @ s.giro(e, -sg * f * .4)
                else:
                    R[k] = Rp @ s.giro(e, -sg * f * (1.15 if nm[-4:-2] != '03' else .8))
            else:
                R[k] = Rp
        t = np.zeros((n, 3))
        for k in range(n):
            p = b.pai[k]
            t[k] = J[k] if p < 0 else t[p] + R[p] @ (J[k] - J[p])
        s.Rm, s.tm = R, t
        X = np.einsum('kij,kj->ki', R[s.wi.ravel()], (np.repeat(s.V, 5, 0) - J[s.wi.ravel()])) + t[s.wi.ravel()]
        X = (X.reshape(-1, 5, 3) * s.ww[..., None]).sum(1)
        dy = -.012 - X[:, 1].min() + .012 + a.get('voo', 0)
        G = ry(giro)
        s.leva = lambda q: G @ (q + [0, dy, 0]) + np.array(raiz)
        return (X + [0, dy, 0]) @ G.T + np.array(raiz)

    @staticmethod
    def giro(e, t):
        K = np.array([[0, -e[2], e[1]], [e[2], 0, -e[0]], [-e[1], e[0], 0]])
        return np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * K @ K

    @classmethod
    def torce(c, d, g):
        return c.giro(UN(d), np.radians(g)) if g else np.eye(3)

    def mao(s, l):
        """posição da mão na última pose"""
        k = s.base.i['middle_01_' + l]
        return s.leva(s.tm[k])


# ---- corrida: ângulos ao longo de um ciclo (0 = pé toca o chão) ----
_P = np.array([0, .15, .35, .5, .65, .8, .92])
_CX = np.array([30, 11, -24, -12, 27, 52, 44])
_JO = np.array([16, 40, 16, 74, 110, 86, 34])
_TO = np.array([4, 28, -18, -22, -12, 0, 4])


def _per(p, v):
    x = np.concatenate([_P - 1, _P, _P + 1])
    y = np.tile(v, 3)
    from scipy.interpolate import CubicSpline
    return CubicSpline(x, y)


_FX, _FJ, _FT = _per(_P, _CX), _per(_P, _JO), _per(_P, _TO)


def correndo(p, amp=1., estilo=0.):
    a = {}
    for l, q in (('l', p % 1), ('r', (p + .5) % 1)):
        a['cx' + l] = float(_FX(q)) * amp
        a['jo' + l] = float(_FJ(q)) * (.6 + .4 * amp)
        a['to' + l] = float(_FT(q))
        a['de' + l] = 28 * float(np.exp(-((q - .33) / .06) ** 2))
        a['ab' + l] = 1.5
    m = np.cos(2 * np.pi * (p - .92))  # perna esquerda à frente: braço direito à frente
    for l, g in (('l', -m), ('r', m)):
        a['br' + l] = (-14 + 36 * g) * amp
        a['ba' + l] = 14 + 4 * estilo
        a['an' + l] = a['br' + l] + 96 + 12 * g
        a['fe' + l] = -20 - 10 * g
    q = (p % .5)
    a.update(inc=8 + 2 * estilo, tor=-9 * m, pel=6 * m, cab=2, punho=.95, voo=.055 * amp * np.sin(np.pi * np.clip((q - .34) / .16, 0, 1)))
    return a


def largada(t, v=0):
    """esperando o tiro, em pé, com um pé à frente; t dá o balanço do corpo"""
    s, o = ('l', 'r') if v % 2 else ('r', 'l')
    b = np.sin(t * 5 + v)
    a = {'cx' + s: 30 + b, 'jo' + s: 32 + 2 * b, 'to' + s: 2, 'cx' + o: -10 + b, 'jo' + o: 20 + 2 * b, 'to' + o: 4, 'de' + o: 22,
         'br' + s: -38 + 2 * b, 'an' + s: 62, 'br' + o: 24 + 2 * b, 'an' + o: 118, 'fe' + s: -14, 'fe' + o: -26, 'ba' + s: 16, 'ba' + o: 12,
         'ab' + s: 3, 'ab' + o: 4, 'inc': 17 + 2 * b + 2 * (v % 3), 'tor': (7 if s == 'r' else -7), 'pel': 0, 'cab': 4, 'punho': .8, 'voo': 0}
    a['to' + s] = a['jo' + s] - a['cx' + s]
    return a


def mistura(a, b, t):
    if t <= 0: return a
    if t >= 1: return b
    r = {}
    for k in set(a) | set(b):
        x, y = a.get(k, 0), b.get(k, 0)
        r[k] = np.array(x, float) * (1 - t) + np.array(y, float) * t if isinstance(x, (tuple, list, np.ndarray)) else x * (1 - t) + y * t
    return r


def vetores(a):
    """braços de ângulo para direção, para misturar com uma pose em que eles sobem"""
    d = lambda th, lat, sg: (sg * np.sin(np.radians(lat)), -np.cos(np.radians(th)) * np.cos(np.radians(lat)), np.sin(np.radians(th)) * np.cos(np.radians(lat)))
    return {**a, **{k + l: d(a[k + l] - a['inc'] * (k == 'br'), a[('ba' if k == 'br' else 'fe') + l], sg) for l, sg in (('l', 1), ('r', -1)) for k in ('br', 'an')}}


def torcendo(t, v):
    """público: braços para cima, palmas ou celular"""
    b = np.sin(t * (7 + v % 3) + v * 1.7)
    a = dict(cxl=3, jol=5 + 4 * abs(b), tol=2 + 4 * abs(b), cxr=-2, jor=5 + 4 * abs(b), tor_=0, inc=3 + 2 * b, tor=6 * np.sin(t * 2 + v), pel=0, cab=0, olha=10 * np.sin(v * 2.1), punho=.35, voo=0, abl=5, abr=5)
    a['tor'] = 5 * np.sin(t * 2 + v)
    k = v % 4
    if k == 0:
        a.update(brl=(.42 + .1 * b, .85, .15), anl=(.12 + .15 * b, .97, .15), brr=(-.42 - .1 * b, .85, .15), anr=(-.12 - .15 * b, .97, .15), ombl=18, ombr=18)
    elif k == 1:
        a.update(brl=(.35, -.75, .55), anl=(-.45 + .16 * b, .35, .8), brr=(-.35, -.75, .55), anr=(.45 - .16 * b, .35, .8))
    elif k == 2:
        a.update(brr=(-.35, .9, .2), anr=(-.1 - .25 * b, .95, .2), ombr=20, brl=(.25, -.95, .1), anl=(.1, -.7, .6), punho=.9)
    else:
        a.update(brl=(.3, -.4, .8), anl=(-.35, .6, .65), brr=(-.3, -.4, .8), anr=(.35, .6, .65), punho=.7)
    return a
