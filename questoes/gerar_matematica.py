#!/usr/bin/env python3
"""Gera questões originais de matemática e raciocínio lógico com resposta calculada.
Cada questão traz enunciado, 5 alternativas (4 no escolar), índice correto e comentário com a resolução.
Determinístico (semente fixa). Uso: python3 gerar_matematica.py saida.json"""
import json, random, sys
from fractions import Fraction

R = random.Random(20261211)
OUT = []

def brl(v):
    s = f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return "R$ " + s

def num(v, dec=2):
    if isinstance(v, Fraction):
        v = float(v)
    if abs(v - round(v)) < 1e-9:
        return f"{int(round(v)):,}".replace(",", ".")
    s = f"{v:,.{dec}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return s.rstrip("0").rstrip(",") if "," in s else s

def add(pub, area, disc, tema, nivel, enun, correct, wrong, com, fmt=str, n=5):
    if any(o["enun"] == enun for o in OUT):
        return
    opts = [correct]
    for w in wrong:
        if fmt(w) not in [fmt(o) for o in opts] and len(opts) < n:
            opts.append(w)
    k = 1
    while len(opts) < n:  # completa com vizinhos plausíveis
        if isinstance(correct, Fraction):
            cand = Fraction(correct.numerator + k, correct.denominator + 2 * k)
        elif isinstance(correct, (int, float)):
            cand = correct * (1 + 0.1 * k)
            if isinstance(correct, int):
                cand = int(round(cand)) + k
        else:
            raise ValueError("faltam distratores: " + enun)
        if fmt(cand) not in [fmt(o) for o in opts]:
            opts.append(cand)
        k += 1
    labels = [fmt(o) for o in opts]
    assert len(set(labels)) == n, (enun, labels)
    order = list(range(n))
    R.shuffle(order)
    alt = [labels[i] for i in order]
    c = order.index(0)
    OUT.append({"pub": pub, "area": area, "disc": disc, "tema": tema, "nivel": nivel,
                "enun": enun, "alt": alt, "c": c, "com": com, "origem": "Original ATLAS (gerada e verificada por cálculo)"})

# ---------- porcentagem ----------
for _ in range(10):
    p = R.choice([1200, 1500, 2400, 3200, 800, 450, 2500, 960])
    a = R.choice([10, 20, 25, 30, 40])
    d = R.choice([10, 20, 25, 30])
    final = p * (1 + a / 100) * (1 - d / 100)
    item = R.choice(["uma geladeira", "um celular", "uma bicicleta", "um sofá", "uma televisão"])
    add("enem", "Matemática e suas Tecnologias", "Matemática", "Porcentagem", 2,
        f"O preço de {item} era {brl(p)}. A loja aumentou esse preço em {a}% e, na semana seguinte, anunciou um desconto de {d}% sobre o novo valor. Qual passou a ser o preço final?",
        final, [p * (1 + (a - d) / 100), p, p * (1 + a / 100), p * (1 - d / 100), p * (1 - (a - d) / 100)],
        f"Aumentos e descontos sucessivos se multiplicam: {brl(p)} × {num(1 + a / 100)} × {num(1 - d / 100)} = {brl(final)}. Não se pode simplesmente somar ou subtrair as porcentagens.",
        fmt=brl)
for _ in range(8):
    total = R.choice([40, 50, 80, 120, 200, 250, 400])
    pct = R.choice([15, 20, 35, 45, 60, 75])
    v = total * pct / 100
    add("escolar", "Ensino Fundamental", "Matemática", "Porcentagem", 1,
        f"Em uma escola com {total} estudantes, {pct}% participaram da feira de ciências. Quantos estudantes participaram?",
        v, [pct, total - v, v / 10, v * 2, total * pct / 10], f"{pct}% de {total} = {pct}/100 × {total} = {num(v)}.", fmt=num, n=4)

# ---------- regra de três ----------
for _ in range(8):
    w1 = R.choice([2, 3, 4, 5, 6]); t1 = R.choice([12, 15, 18, 20, 24, 30]); w2 = R.choice([x for x in [2, 3, 4, 5, 6, 8, 10, 12] if x != w1])
    if (w1 * t1) % w2:
        continue
    t2 = w1 * t1 // w2
    add("concurso", "Matemática", "Matemática", "Regra de três inversa", 2,
        f"{w1} pedreiros, trabalhando no mesmo ritmo, concluem um muro em {t1} dias. Em quantos dias {w2} pedreiros, no mesmo ritmo, concluiriam o mesmo muro?",
        t2, [t1 * w2 // w1 if (t1 * w2) % w1 == 0 else t1 + w2, t1, t1 + (w1 - w2), w1 * t1, t2 + 2],
        f"Mais trabalhadores, menos dias (grandezas inversamente proporcionais): {w1} × {t1} = {w2} × x, logo x = {t2} dias.", fmt=lambda v: f"{num(v)} dias")
for _ in range(8):
    km = R.choice([120, 150, 180, 240, 300]); l = R.choice([10, 12, 15, 20]); km2 = R.choice([360, 450, 480, 600, 720])
    v = Fraction(l * km2, km)
    if v.denominator != 1:
        continue
    add("enem", "Matemática e suas Tecnologias", "Matemática", "Regra de três direta", 1,
        f"Um carro consome {l} litros de combustível para percorrer {km} km. Mantendo o mesmo consumo, quantos litros serão necessários para uma viagem de {km2} km?",
        int(v), [int(v) + l, km2 // l, int(v) // 2, int(v) * 2, l * km2 // 100],
        f"Consumo constante: {l}/{km} = x/{km2} ⇒ x = {l} × {km2} / {km} = {int(v)} litros.", fmt=lambda v: f"{num(v)} litros")

# ---------- juros ----------
for _ in range(8):
    c = R.choice([1000, 2000, 5000, 8000, 10000]); i = R.choice([2, 3, 5, 10]); t = R.choice([2, 3])
    comp = c * (1 + i / 100) ** t; simp = c * (1 + i * t / 100)
    add("concurso", "Matemática", "Matemática Financeira", "Juros compostos", 2,
        f"Um capital de {brl(c)} foi aplicado a juros compostos de {i}% ao mês, durante {t} meses, sem retiradas. Qual o montante ao final do período?",
        comp, [simp, c * i * t / 100, c + c * i / 100, comp - c, c * (1 + i / 100) ** (t + 1)],
        f"Juros compostos: M = C(1 + i)^t = {brl(c)} × {num(1 + i / 100)}^{t} = {brl(comp)}. Em juros simples, o montante seria {brl(simp)}.", fmt=brl)
for _ in range(6):
    c = R.choice([1200, 1500, 3000, 4000]); i = R.choice([1, 2, 3, 4]); t = R.choice([5, 6, 8, 10])
    j = c * i * t / 100
    add("concurso", "Matemática", "Matemática Financeira", "Juros simples", 1,
        f"Quanto rende de juros um capital de {brl(c)} aplicado a juros simples de {i}% ao mês durante {t} meses?",
        j, [c + j, c * i / 100, j * 2, c * ((1 + i / 100) ** t - 1), j / 2],
        f"Juros simples: J = C × i × t = {brl(c)} × {i}% × {t} = {brl(j)}.", fmt=brl)

# ---------- equações ----------
for _ in range(10):
    x = R.randint(2, 15); a = R.randint(2, 9); b = R.randint(1, 30); c = a * x + b
    add("escolar", "Ensino Fundamental", "Matemática", "Equação do 1º grau", 1,
        f"Qual é o valor de x na equação {a}x + {b} = {c}?",
        x, [x + 1, (c + b) / a, c - b, x - 1, c / a], f"{a}x = {c} − {b} = {c - b}, então x = {c - b}/{a} = {x}.", fmt=num, n=4)
for _ in range(6):
    r1 = R.randint(1, 9); r2 = R.randint(1, 9)
    if r1 == r2:
        continue
    s, p = r1 + r2, r1 * r2
    add("enem", "Matemática e suas Tecnologias", "Matemática", "Equação do 2º grau", 2,
        f"A soma das raízes da equação x² − {s}x + {p} = 0 é igual a:",
        s, [p, -s, s + 1, p - s, s * 2], f"Pelas relações de Girard, soma = −b/a = {s} (as raízes são {min(r1, r2)} e {max(r1, r2)}).", fmt=num)

# ---------- geometria ----------
for _ in range(12):
    a = R.choice([4, 5, 6, 8, 10, 12]); b = R.choice([3, 6, 7, 9, 15])
    add("escolar", "Ensino Fundamental", "Matemática", "Área e perímetro", 1,
        f"Um terreno retangular mede {a} m por {b} m. Qual é a sua área?",
        a * b, [2 * (a + b), a + b, a * b * 2, (a * b) // 2], f"Área do retângulo = base × altura = {a} × {b} = {a * b} m². O perímetro seria {2 * (a + b)} m.",
        fmt=lambda v: f"{num(v)} m²", n=4)
for r in [2, 3, 4, 5, 6, 10]:
    pass
    r = r
    add("enem", "Matemática e suas Tecnologias", "Matemática", "Círculo", 2,
        f"Uma praça circular tem raio de {r} m. Usando π = 3, qual é a área da praça?",
        3 * r * r, [2 * 3 * r, 3 * r, 3 * 2 * r * 2 * r, r * r], f"Área do círculo = πr² = 3 × {r}² = {3 * r * r} m². O comprimento da circunferência seria 2πr = {6 * r} m.",
        fmt=lambda v: f"{num(v)} m²")
for a, b, c in [(3, 4, 5), (6, 8, 10), (5, 12, 13), (9, 12, 15), (8, 15, 17)]:
    add("concurso", "Raciocínio Lógico", "Matemática", "Teorema de Pitágoras", 1,
        f"Uma escada de {c} m está apoiada em um muro, com o pé a {a} m da base do muro. A que altura a escada toca o muro?",
        b, [c - a, c + a, a + 1, (a + c) // 2, b + 2], f"Pitágoras: {c}² = {a}² + h² ⇒ h² = {c * c - a * a} ⇒ h = {b} m.", fmt=lambda v: f"{num(v)} m")

# ---------- probabilidade e estatística ----------
for _ in range(8):
    az = R.randint(2, 8); vm = R.randint(2, 8); br = R.randint(1, 6); t = az + vm + br
    f = Fraction(vm, t)
    add("enem", "Matemática e suas Tecnologias", "Matemática", "Probabilidade", 2,
        f"Uma urna contém {az} bolas azuis, {vm} vermelhas e {br} brancas, idênticas ao tato. Retirando-se uma bola ao acaso, qual a probabilidade de ela ser vermelha?",
        f, [Fraction(vm, t - vm) if t != vm else Fraction(1, 2), Fraction(1, 3), Fraction(az, t), Fraction(vm, az + br + 1), Fraction(1, t)],
        f"Casos favoráveis / casos possíveis = {vm}/{t}" + (f" = {f.numerator}/{f.denominator}." if f.denominator != t else "."),
        fmt=lambda v: f"{v.numerator}/{v.denominator}")
for _ in range(8):
    notas = sorted(R.sample(range(4, 11), 4)); notas.append(R.randint(4, 10))
    m = Fraction(sum(notas), len(notas))
    srt = sorted(notas); med = srt[2]
    add("escolar", "Ensino Médio", "Matemática", "Média aritmética", 1,
        f"As notas de uma estudante em cinco provas foram {', '.join(map(str, notas[:-1]))} e {notas[-1]}. Qual é a média aritmética dessas notas?",
        float(m), [med, float(m) + 0.5, sum(notas), max(notas) - min(notas)], f"Média = ({' + '.join(map(str, notas))}) / 5 = {sum(notas)}/5 = {num(float(m))}.", fmt=num, n=4)

# ---------- sequências ----------
for _ in range(6):
    a1 = R.randint(1, 10); r = R.randint(2, 7); n = R.choice([10, 12, 15, 20])
    an = a1 + (n - 1) * r
    add("concurso", "Raciocínio Lógico", "Raciocínio Lógico", "Progressão aritmética", 1,
        f"Na sequência {a1}, {a1 + r}, {a1 + 2 * r}, {a1 + 3 * r}, ..., qual é o {n}º termo?",
        an, [a1 + n * r, an - r, n * r, a1 * n, an + 1], f"PA de razão {r}: aₙ = a₁ + (n − 1)r = {a1} + {n - 1} × {r} = {an}.", fmt=num)
for _ in range(5):
    a1 = R.choice([1, 2, 3, 5]); q = R.choice([2, 3]); n = R.choice([5, 6, 7])
    an = a1 * q ** (n - 1)
    add("concurso", "Raciocínio Lógico", "Raciocínio Lógico", "Progressão geométrica", 2,
        f"Na sequência {a1}, {a1 * q}, {a1 * q * q}, {a1 * q ** 3}, ..., qual é o {n}º termo?",
        an, [a1 * q ** n, an // q * (q - 1) + a1, a1 + (n - 1) * q, an + q, an * q], f"PG de razão {q}: aₙ = a₁·q^(n−1) = {a1} × {q}^{n - 1} = {an}.", fmt=num)

# ---------- lógica proposicional (textual, verificada por tabela) ----------
props = [("Pedro estuda", "Pedro passa na prova"), ("chove", "a rua fica molhada"), ("Ana viaja", "Ana tira férias"),
         ("o sistema está ativo", "o alarme dispara"), ("Lucas treina", "Lucas melhora o tempo"), ("a loja abre", "há clientes")]
neg = {"estuda": "não estuda", "passa": "não passa", "chove": "não chove", "fica": "não fica", "viaja": "não viaja", "tira": "não tira",
       "está": "não está", "dispara": "não dispara", "treina": "não treina", "melhora": "não melhora", "abre": "não abre", "há": "não há"}
def negar(frase):
    for k, v in neg.items():
        if f" {k} " in f" {frase} ":
            return (" " + frase + " ").replace(f" {k} ", f" {v} ", 1).strip()
    return "não é verdade que " + frase
for p, q in props:
    add("concurso", "Raciocínio Lógico", "Raciocínio Lógico", "Negação da condicional", 2,
        f"Considere a proposição: “Se {p}, então {q}.” Qual é a sua negação lógica?",
        f"{p[0].upper() + p[1:]} e {negar(q)}.",
        [f"Se {negar(p)}, então {negar(q)}.", f"Se {q}, então {p}.", f"{negar(p)[0].upper() + negar(p)[1:]} ou {q}.", f"{negar(p)[0].upper() + negar(p)[1:]} e {negar(q)}."],
        "A condicional p → q só é falsa quando p é verdadeira e q é falsa; logo, ~(p → q) ≡ p ∧ ~q.")
    add("concurso", "Raciocínio Lógico", "Raciocínio Lógico", "Equivalências lógicas", 2,
        f"Uma proposição logicamente equivalente a “Se {p}, então {q}” é:",
        f"Se {negar(q)}, então {negar(p)}.",
        [f"Se {q}, então {p}.", f"Se {negar(p)}, então {negar(q)}.", f"{p[0].upper() + p[1:]} e {negar(q)}.", f"{p[0].upper() + p[1:]} ou {q}."],
        "A contrapositiva (~q → ~p) é equivalente a p → q. A recíproca (q → p) e a inversa (~p → ~q) não são equivalentes. Também vale p → q ≡ ~p ∨ q.")

# ---------- unidades e escala ----------
for _ in range(6):
    esc = R.choice([50000, 100000, 200000, 250000]); cm = R.choice([2, 3, 4, 5, 8])
    km = esc * cm / 100000
    add("enem", "Matemática e suas Tecnologias", "Matemática", "Escala", 2,
        f"Em um mapa na escala 1:{num(esc)}, a distância entre duas cidades é de {cm} cm. Qual é a distância real entre elas?",
        km, [km * 10, km / 10, esc * cm / 1000, cm * esc / 100], f"Cada 1 cm no mapa equivale a {num(esc)} cm reais = {num(esc / 100000)} km. Assim, {cm} cm correspondem a {num(km)} km.", fmt=lambda v: f"{num(v)} km")
for _ in range(5):
    L = R.choice([1.5, 2, 2.5, 3, 4.5]); ml = int(L * 1000)
    add("escolar", "Ensino Fundamental", "Matemática", "Unidades de medida", 1,
        f"Uma garrafa contém {num(L)} litros de suco. Quantos mililitros isso representa?",
        ml, [ml // 10, ml * 10, int(L * 100)], f"1 L = 1000 mL, portanto {num(L)} L = {num(ml)} mL.", fmt=lambda v: f"{num(v)} mL", n=4)


# ---------- lote 2: novos modelos ----------
from math import comb, factorial, gcd
for n in [3, 4, 5, 6, 7]:
    add("concurso", "Raciocínio Lógico", "Raciocínio Lógico", "Análise combinatória", 2,
        f"De quantas maneiras diferentes {n} pessoas podem se sentar lado a lado em um banco com {n} lugares?",
        factorial(n), [n * n, factorial(n - 1), n * (n - 1), 2 ** n, factorial(n) // 2],
        f"Permutação simples: P{n} = {n}! = {factorial(n)}.", fmt=num)
for n, k in [(5, 2), (6, 2), (7, 3), (8, 2), (10, 3), (6, 3)]:
    add("enem", "Matemática e suas Tecnologias", "Matemática", "Análise combinatória", 3,
        f"Uma comissão de {k} pessoas será escolhida entre {n} candidatos, sem distinção de cargos. Quantas comissões diferentes são possíveis?",
        comb(n, k), [factorial(n) // factorial(n - k), n * k, comb(n, k) * 2, n + k, comb(n, k - 1)],
        f"A ordem não importa: combinação C({n},{k}) = {n}! / ({k}!·{n - k}!) = {comb(n, k)}. Se a ordem importasse (arranjo), seriam {factorial(n) // factorial(n - k)}.", fmt=num)
for n, k in [(5, 2), (6, 3), (8, 3), (10, 2)]:
    add("concurso", "Raciocínio Lógico", "Raciocínio Lógico", "Análise combinatória", 3,
        f"Entre {n} funcionários, serão escolhidos um presidente e um vice{' e um secretário' if k == 3 else ''} de uma comissão. De quantas formas isso pode ser feito?",
        factorial(n) // factorial(n - k), [comb(n, k), n ** k, n * k, factorial(n), factorial(n) // factorial(n - k) // 2],
        f"Os cargos são diferentes, então a ordem importa: arranjo A({n},{k}) = {' × '.join(str(n - i) for i in range(k))} = {factorial(n) // factorial(n - k)}.", fmt=num)
for _ in range(8):
    a = R.choice([2, 3, 4, 5]); b = R.choice([1, 2, 3, 5, 10]); x = R.choice([3, 4, 5, 6, 10])
    y = a * x + b
    add("enem", "Matemática e suas Tecnologias", "Matemática", "Função afim", 2,
        f"Um aplicativo de transporte cobra uma taxa fixa de {brl(b)} mais {brl(a)} por quilômetro rodado. Quanto custa uma corrida de {x} km?",
        float(y), [float(a * x), float((a + b) * x), float(y + a), float(a + b + x), float(b * x + a)],
        f"f(x) = {num(a)}x + {num(b)} ⇒ f({x}) = {num(a)} × {x} + {num(b)} = {brl(y)}.", fmt=brl)
for _ in range(6):
    c = R.choice([40, 50, 80, 100, 120, 200]); l = R.choice([20, 25, 30, 50])
    v = c * (1 + l / 100)
    add("concurso", "Matemática", "Matemática Financeira", "Lucro e preço de venda", 2,
        f"Um comerciante compra um produto por {brl(c)} e quer vendê-lo com lucro de {l}% sobre o custo. Qual deve ser o preço de venda?",
        v, [c * l / 100, c / (1 - l / 100), c + l, c * (1 - l / 100), v + 10],
        f"Preço = custo × (1 + {l}%) = {brl(c)} × {num(1 + l / 100)} = {brl(v)}.", fmt=brl)
for _ in range(6):
    a = R.choice([4, 6, 8, 10, 12, 15]); b = R.choice([6, 9, 10, 14, 20])
    m = a * b // gcd(a, b)
    add("escolar", "Ensino Fundamental", "Matemática", "MMC", 2,
        f"Dois ônibus saem juntos do terminal às 6h. Um parte novamente a cada {a} minutos e o outro a cada {b} minutos. Depois de quantos minutos eles voltarão a sair juntos pela primeira vez?",
        m, [a * b if a * b != m else m + a, gcd(a, b) if gcd(a, b) > 1 else m - a, a + b, m * 2], f"É o MMC({a}, {b}) = {m} minutos: o menor múltiplo comum aos dois intervalos.", fmt=lambda v: f"{num(v)} minuto" + ("s" if v != 1 else ""), n=4)
for _ in range(6):
    b = R.choice([4, 6, 8, 10, 12]); h = R.choice([3, 5, 6, 7, 9])
    add("escolar", "Ensino Fundamental", "Matemática", "Área do triângulo", 1,
        f"Qual é a área de um triângulo com base de {b} cm e altura de {h} cm?",
        b * h / 2, [b * h, b + h, (b + h) * 2], f"Área = base × altura / 2 = {b} × {h} / 2 = {num(b * h / 2)} cm².", fmt=lambda v: f"{num(v)} cm²", n=4)
for _ in range(6):
    a = R.choice([2, 3, 4, 5]); b = R.choice([2, 3, 4, 6]); c = R.choice([1, 2, 3, 5])
    v = a * b * c
    add("enem", "Matemática e suas Tecnologias", "Matemática", "Volume", 2,
        f"Uma caixa-d’água tem formato de paralelepípedo com {a} m de comprimento, {b} m de largura e {c} m de altura. Quantos litros ela comporta quando cheia?",
        v * 1000, [v, v * 100, (a + b + c) * 1000, v * 10000, 2 * (a * b + a * c + b * c) * 1000],
        f"V = {a} × {b} × {c} = {v} m³. Como 1 m³ = 1000 L, a capacidade é {num(v * 1000)} L.", fmt=lambda v: f"{num(v)} litros")
for _ in range(5):
    h = R.choice([1, 2, 3]); m = R.choice([15, 20, 30, 45])
    tot = h * 60 + m
    add("escolar", "Ensino Fundamental", "Matemática", "Medidas de tempo", 1,
        f"Um filme dura {h} h {m} min. Quantos minutos isso representa?",
        tot, [h * 100 + m, h + m, h * 60], f"{h} h = {h * 60} min; {h * 60} + {m} = {tot} min.", fmt=lambda v: f"{num(v)} min", n=4)
for _ in range(6):
    a = R.choice([800, 1000, 1200, 1500, 2000]); b = a + R.choice([100, 200, 300, 400, 500])
    pct = (b - a) / a * 100
    if abs(pct - round(pct)) > 1e-9:
        continue
    add("enem", "Matemática e suas Tecnologias", "Matemática", "Variação percentual", 2,
        f"O aluguel de um imóvel passou de {brl(a)} para {brl(b)}. Qual foi o aumento percentual?",
        pct, [(b - a) / b * 100, b - a, pct / 2, pct + 5, (b - a) / 10],
        f"Aumento = ({num(b)} − {num(a)}) / {num(a)} = {num(b - a)} / {num(a)} = {num(pct)}%. A base é sempre o valor inicial.",
        fmt=lambda v: f"{num(v, 1)}%")


# ---------- lote 3: novos modelos ----------
from math import gcd
for _ in range(10):
    a, b = R.choice([(1, 2), (1, 3), (2, 3), (1, 4), (3, 4), (2, 5)]); c, d = R.choice([(1, 2), (1, 3), (1, 4), (1, 6), (2, 3)])
    s = Fraction(a, b) + Fraction(c, d)
    add("escolar", "Ensino Fundamental", "Matemática", "Frações", 2,
        f"Quanto é {a}/{b} + {c}/{d}?", s, [Fraction(a + c, b + d), Fraction(a * c, b * d), s + Fraction(1, b * d)],
        f"Reduzindo ao mesmo denominador {b * d // gcd(b, d)}: {a}/{b} + {c}/{d} = " + (f"{s.numerator}/{s.denominator}." if s.denominator != 1 else f"{s.numerator} inteiro."),
        fmt=lambda v: f"{v.numerator}/{v.denominator}" if v.denominator != 1 else str(v.numerator), n=4)
for _ in range(8):
    p0 = R.choice([60, 80, 120, 150, 200, 250, 90]); d = R.choice([10, 15, 20, 25, 30, 40])
    f = p0 * (1 - d / 100)
    add("escolar", "Ensino Fundamental", "Matemática", "Porcentagem", 1,
        f"Uma camiseta custa {brl(p0)} e está com {d}% de desconto. Qual é o preço com desconto?",
        f, [p0 * d / 100, p0 - d, p0 * (1 + d / 100)], f"Desconto = {d}% de {brl(p0)} = {brl(p0 * d / 100)}. Preço final = {brl(p0)} − {brl(p0 * d / 100)} = {brl(f)}.", fmt=brl, n=4)
for _ in range(8):
    tot = R.choice([1200, 1500, 2400, 3000, 3600, 6000]); a, b = R.choice([(1, 2), (2, 3), (1, 3), (3, 5), (1, 4)])
    pa = tot * a / (a + b)
    if pa != int(pa): continue
    add("concurso", "Matemática", "Matemática", "Divisão proporcional", 2,
        f"Dois sócios vão dividir um lucro de {brl(tot)} na razão {a} para {b}. Quanto recebe o sócio com a menor parte?",
        pa, [tot / 2, tot * a / b, tot - pa, tot / (a + b), pa + tot / 10],
        f"Divide-se o total em {a} + {b} = {a + b} partes: {brl(tot)} / {a + b} = {brl(tot / (a + b))} por parte. A menor parte recebe {a} × {brl(tot / (a + b))} = {brl(pa)}.", fmt=brl)
for _ in range(8):
    n1, n2, n3 = R.sample([4, 5, 6, 7, 8, 9, 10], 3); p1, p2, p3 = R.choice([(1, 2, 3), (2, 3, 5), (1, 1, 2), (3, 3, 4)])
    m = Fraction(n1 * p1 + n2 * p2 + n3 * p3, p1 + p2 + p3)
    add("enem", "Matemática e suas Tecnologias", "Matemática", "Média ponderada", 2,
        f"Em um curso, as provas têm pesos {p1}, {p2} e {p3}. Um aluno tirou {n1}, {n2} e {n3}, respectivamente. Qual foi sua média ponderada?",
        float(m), [float(Fraction(n1 + n2 + n3, 3)), float(m) + 0.5, float(m) - 0.5, float(n1 * p1 + n2 * p2 + n3 * p3)],
        f"Média ponderada = ({n1}×{p1} + {n2}×{p2} + {n3}×{p3}) / ({p1}+{p2}+{p3}) = {n1 * p1 + n2 * p2 + n3 * p3}/{p1 + p2 + p3} = {num(float(m))}.", fmt=lambda v: num(v, 2))
for _ in range(8):
    v = sorted(R.sample(range(10, 60), 6)); v.insert(R.randint(0, 6), R.choice(v))
    s = sorted(v); med = s[3]; moda = max(set(v), key=v.count)
    add("enem", "Matemática e suas Tecnologias", "Matemática", "Mediana e moda", 2,
        f"As temperaturas máximas (°C) de uma semana foram: {', '.join(map(str, v))}. Qual é a mediana desses valores?",
        med, [round(sum(v) / 7, 1), moda if moda != med else med + 1, s[2], s[4], max(v) - min(v)],
        f"Em ordem crescente: {', '.join(map(str, s))}. Com 7 valores, a mediana é o 4º: {med}. A moda (valor mais frequente) é {moda}.", fmt=lambda x: f"{num(x, 1)} °C")
for kmh in [36, 54, 72, 90, 108, 18]:
    add("enem", "Ciências da Natureza e suas Tecnologias", "Física", "Conversão de unidades", 1,
        f"Um veículo trafega a {kmh} km/h. Qual é essa velocidade em metros por segundo?",
        kmh / 3.6, [kmh * 3.6, kmh / 60, kmh * 1000 / 60, kmh / 36], f"Para converter km/h em m/s, divide-se por 3,6: {kmh} / 3,6 = {num(kmh / 3.6)} m/s.", fmt=lambda x: f"{num(x, 1)} m/s")
for m, v in [(500, 250), (270, 100), (1000, 1250), (780, 100), (200, 250), (900, 1000)]:
    d = m / v
    add("enem", "Ciências da Natureza e suas Tecnologias", "Química", "Densidade", 2,
        f"Um objeto de {m} g ocupa um volume de {v} cm³. Qual é a sua densidade?",
        d, [v / m, m * v / 1000, d * 10, d + 1], f"d = m / V = {m} g / {v} cm³ = {num(d)} g/cm³." + (" Como é menor que 1 g/cm³, flutuaria na água." if d < 1 else ""), fmt=lambda x: f"{num(x, 2)} g/cm³")
for _ in range(8):
    p = R.choice([1000, 1500, 2000, 4000, 5500]); h = R.choice([0.5, 1, 2]); dias = 30; tar = R.choice([0.8, 0.9, 1.0])
    kwh = p * h * dias / 1000; cost = kwh * tar
    add("enem", "Ciências da Natureza e suas Tecnologias", "Física", "Consumo de energia", 2,
        f"Um aparelho de {num(p)} W é usado {num(h)} h por dia, durante {dias} dias. Se o kWh custa {brl(tar)}, qual o custo mensal desse uso?",
        cost, [cost * 10, p * h * tar, kwh, cost / 2, cost * 1000 / 30], f"Energia = {num(p / 1000)} kW × {num(h)} h × {dias} = {num(kwh)} kWh. Custo = {num(kwh)} × {brl(tar)} = {brl(cost)}.", fmt=brl)
for _ in range(6):
    x = R.randint(3, 12); y = R.randint(1, 10)
    if x == y: continue
    s, d = x + y, x - y
    add("escolar", "Ensino Médio", "Matemática", "Sistema de equações", 2,
        f"Dois números somam {s} e a diferença entre eles é {d}. Qual é o maior deles?",
        x, [y, s // 2 if s // 2 != x else s, d, s + d], f"x + y = {s} e x − y = {d}. Somando: 2x = {s + d} ⇒ x = {x} (e y = {y}).", fmt=num, n=4)
for _ in range(6):
    f = R.randint(25, 45); k = R.randint(2, 4); diff = f - k * 0
    # idade do pai é k vezes a do filho daqui a n anos
    son = R.randint(5, 15); dad = k * son
    add("concurso", "Raciocínio Lógico", "Raciocínio Lógico", "Problemas com idades", 2,
        f"Hoje, a idade de um pai é {k} vezes a do filho. Juntos, eles têm {dad + son} anos. Quantos anos tem o filho?",
        son, [dad, (dad + son) // 2, son + k, (dad + son) // k], f"Filho = x, pai = {k}x. Então x + {k}x = {dad + son} ⇒ {k + 1}x = {dad + son} ⇒ x = {son}.", fmt=lambda v: f"{num(v)} anos")
for a in [20, 35, 48, 55, 67, 72]:
    add("escolar", "Ensino Fundamental", "Matemática", "Ângulos", 1,
        f"Qual é o complemento de um ângulo de {a}°?",
        90 - a, [180 - a, a, 360 - a], f"Ângulos complementares somam 90°: 90° − {a}° = {90 - a}°. O suplemento seria {180 - a}°.", fmt=lambda v: f"{num(v)}°", n=4)
for _ in range(6):
    a1 = R.randint(1, 6); r = R.randint(2, 5); n = R.choice([10, 12, 20])
    an = a1 + (n - 1) * r; sn = (a1 + an) * n // 2
    add("enem", "Matemática e suas Tecnologias", "Matemática", "Soma da PA", 3,
        f"Uma pessoa guardou R$ {a1},00 na primeira semana e, a cada semana, R$ {r},00 a mais que na anterior. Quanto terá guardado ao final de {n} semanas?",
        float(sn), [float(an), float(a1 * n + r), float(an * n), float(sn - an), float(sn + r * n)],
        f"PA com a₁ = {a1} e r = {r}: a{n} = {a1} + {n - 1}×{r} = {an}. Soma = (a₁ + aₙ)·n/2 = ({a1} + {an})×{n}/2 = {brl(sn)}.", fmt=brl)
for b, e in [(3.2, 5), (1.5, 8), (6.02, 23), (4, 3), (2.5, -3), (7.1, -6)]:
    add("enem", "Matemática e suas Tecnologias", "Matemática", "Notação científica", 2,
        f"Qual número está escrito como {num(b)} × 10^{e}?",
        b * 10 ** e, [b * 10 ** (e - 1), b * 10 ** (e + 1), b * e, b * 10 ** (e + 2)], f"Desloca-se a vírgula {abs(e)} casa(s) para a {'direita' if e > 0 else 'esquerda'}: {num(b)} × 10^{e} = {num(b * 10 ** e, 8)}.",
        fmt=lambda x: num(x, 8))

json.dump(OUT, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print(len(OUT), "questões geradas")
