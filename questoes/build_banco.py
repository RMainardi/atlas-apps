#!/usr/bin/env python3
"""Monta o banco de questões do estudo.ia (banco59.json) a partir do gerador matemático e dos lotes escritos.
Valida estrutura, duplicidade e distribuição. Uso: python3 build_banco.py saida.json"""
import json, random, subprocess, sys, hashlib, os, importlib.util
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
R = random.Random(59)

def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + ".py"))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

def item(pub, area, disc, tema, nivel, enun, alts, com):
    order = list(range(len(alts))); R.shuffle(order)
    return {"pub": pub, "area": area, "disc": disc, "tema": tema, "nivel": nivel, "enun": enun,
            "alt": [alts[i] for i in order], "c": order.index(0), "com": com, "origem": "Original ATLAS"}

tmp = os.path.join(HERE, ".mat.json")
subprocess.run([sys.executable, os.path.join(HERE, "gerar_matematica.py"), tmp], check=True, stdout=subprocess.DEVNULL)
qs = json.load(open(tmp, encoding="utf-8")); os.remove(tmp)

en = load("lote1_enem")
for t in en.Q: qs.append(item("enem", *t))
ce = load("lote1_concurso_escolar")
for t in ce.CONC: qs.append(item("concurso", *t))
for t in ce.ESC: qs.append(item("escolar", *t))
l2 = load("lote2")
for t in l2.ENEM: qs.append(item("enem", *t))
for t in l2.CONC: qs.append(item("concurso", *t))
for t in l2.ESC: qs.append(item("escolar", *t))

errs = []
seen = set()
for q in qs:
    n = 4 if q["pub"] == "escolar" else 5
    if len(q["alt"]) != n: errs.append(("nalt", q["enun"][:60], len(q["alt"])))
    if len(set(q["alt"])) != len(q["alt"]): errs.append(("dup alt", q["enun"][:60]))
    if not (0 <= q["c"] < n): errs.append(("c", q["enun"][:60]))
    if q["nivel"] not in (1, 2, 3): errs.append(("nivel", q["enun"][:60]))
    if len(q["com"]) < 20: errs.append(("com", q["enun"][:60]))
    if q["enun"] in seen: errs.append(("dup enun", q["enun"][:60]))
    seen.add(q["enun"])
if errs:
    for e in errs: print("ERRO", e)
    sys.exit(1)
for i, q in enumerate(qs):
    q["id"] = "q" + hashlib.sha1(q["enun"].encode()).hexdigest()[:8]
assert len({q["id"] for q in qs}) == len(qs)
pos = Counter(q["c"] for q in qs)
json.dump({"v": 1, "lote": 2, "q": qs}, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print(len(qs), "questões;", dict(Counter(q["pub"] for q in qs)), "posições do gabarito:", dict(sorted(pos.items())))
print(dict(Counter((q["pub"], q["disc"]) for q in qs)))
