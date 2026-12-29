"""Gera os SVGs do capítulo 2: ajustes e bases de B-splines.

Dados simulados em torno de uma reta e de uma curva com dois máximos
locais. Os ajustes usam o motor do app (app/models.py). Uso:
python figuras_cap2.py <pasta de saída>.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "app"))
from models import (  # noqa: E402
    BSplineRegression, PolynomialRegression, PSplineRegression,
    SimpleLinearRegression)

VERDE, CINZA, TINTA = "#17633F", "#8A93A3", "#141B2B"
L, A, MX, TOPO, BASE = 460, 290, 14, 12, 272
Y0, Y1 = -0.75, 2.75
N_PONTOS, A_BAIXO = 120, 158


def curva(x):
    """Curva verdadeira: tendência suave com dois máximos locais."""
    return (0.4 * x + 1.7 * np.exp(-((x - 0.27) / 0.065) ** 2)
            + 1.1 * np.exp(-((x - 0.68) / 0.08) ** 2))


def reta(x):
    """Curva verdadeira do caso em que a relação é linear."""
    return -0.1 + 1.9 * x


def px(x, y):
    """Converte as coordenadas dos dados para as do painel."""
    return (MX + 6 + x * (L - 2 * MX - 12),
            BASE - (np.clip(y, Y0, Y1) - Y0) / (Y1 - Y0) * (BASE - TOPO))


def caminho(x, y):
    """Monta o atributo d de um path a partir de uma polilinha."""
    return "M" + "L".join(f"{a:.1f} {b:.1f}" for a, b in zip(*px(x, y)))


def painel(x, y, modelo, real, rotulo):
    """Desenha um painel com pontos, curva verdadeira e ajuste."""
    modelo.fit(x, y)
    g = np.linspace(0, 1, 400)
    aj = modelo.predict(g)
    pts = "".join(f'<circle cx="{a:.1f}" cy="{b:.1f}" r="3"/>'
                  for a, b in zip(*px(x, y)))
    print(rotulo, "R2", round(modelo.r_squared(x, y), 3))
    return (f'<svg viewBox="0 0 {L} {A}" role="img" '
            f'aria-label="{rotulo}, dados simulados">'
            f'<path d="M{MX} {TOPO - 6}V{BASE + 4}H{L - MX}" fill="none" '
            'stroke="#98A0B0" stroke-width="1.5"/>'
            f'<g fill="{CINZA}" fill-opacity=".6">{pts}</g>'
            f'<path d="{caminho(g, real(g))}" fill="none" stroke="{TINTA}" '
            'stroke-width="1.8" stroke-dasharray="6 5"/>'
            f'<path d="{caminho(g, aj)}" fill="none" stroke="{VERDE}" '
            'stroke-width="3.2" stroke-linejoin="round"/></svg>')


def painel_spline(x, y, m, unido=True):
    """Desenha o spline cúbico com m nós ou, solto, um cúbico por trecho."""
    fim = A_BAIXO - 8
    nos = np.linspace(x[0], x[-1], m)

    def tela(a, b):
        return (MX + 6 + np.asarray(a) * (L - 2 * MX - 12),
                fim - (np.asarray(b) + 0.6) / 2.75 * (fim - 6))

    def linha(a, b):
        return "M" + "L".join(f"{u:.1f} {v:.1f}" for u, v in zip(*tela(a, b)))

    if unido:
        spline = BSplineRegression(3, m)
        spline.fit(x, y)
        g = np.linspace(nos[0], nos[-1], 900)
        ajuste = linha(g, spline.predict(g))
    else:
        ajuste = ""
        trecho = np.clip(np.searchsorted(nos, x, "right") - 1, 0, m - 2)
        for i, (a, b) in enumerate(zip(nos[:-1], nos[1:])):
            cubico = PolynomialRegression(3)
            cubico.fit(x[trecho == i], y[trecho == i])
            g = np.linspace(a, b, 80)
            aj = cubico.predict(g)
            vis = (aj > -0.6) & (aj < 2.15)
            ajuste += linha(g[vis], aj[vis])
    grade = "".join(f"M{u:.1f} 6V{fim}" for u in tela(nos, 0 * nos)[0])
    pts = "".join(f'<circle cx="{u:.1f}" cy="{v:.1f}" r="2.3"/>'
                  for u, v in zip(*tela(x, y)))
    g = np.linspace(0, 1, 400)
    return (f'<svg viewBox="0 0 {L} {A_BAIXO}" role="img" aria-label="Ajuste '
            f'com {m} nós, dados simulados">'
            f'<path d="{grade}" stroke="#B9D3C5" '
            f'stroke-width="{1.3 if m < 20 else 0.8}"/>'
            f'<path d="M{MX} 2V{fim}H{L - MX}" fill="none" '
            'stroke="#98A0B0" stroke-width="1.5"/>'
            f'<g fill="{CINZA}" fill-opacity=".6">{pts}</g>'
            f'<path d="{linha(g, curva(g))}" fill="none" stroke="{TINTA}" '
            'stroke-width="1.4" stroke-dasharray="5 4"/>'
            f'<path d="{ajuste}" fill="none" stroke="{VERDE}" '
            'stroke-width="2.6" stroke-linejoin="round"/></svg>')


def painel_base(grau, m=6):
    """Desenha em [a, b] a base de um grau, com uma função em destaque."""
    fim = A_BAIXO - 20

    def tela(a, b):
        return (MX + 6 + np.asarray(a) / (m - 1) * (L - 2 * MX - 12),
                fim - np.asarray(b) / 1.12 * (fim - 6))

    modelo = BSplineRegression(grau, m)
    nos = np.arange(-grau, m + grau, dtype=float)
    fundo = destaque = degrau = ""
    for j in range(m + grau - 1):
        g = np.linspace(max(nos[j], 0), min(nos[j + grau + 1], m - 1), 160)
        b = modelo._cox_de_boor(np.minimum(g, g[-1] - 1e-9), nos, grau)[:, j]
        d = "M" + "L".join(f"{u:.1f} {v:.1f}" for u, v in zip(*tela(g, b)))
        if j == grau + 1:
            destaque = d
            if grau == 0:
                degrau = "".join(f"M{u:.1f} {tela(0, 1)[1]:.1f}V{fim}"
                                 for u in tela(nos[j:j + 2], 0 * nos[:2])[0])
        else:
            fundo += d

    grade = "".join(f"M{u:.1f} 6V{fim}"
                    for u in tela(np.arange(m), np.zeros(m))[0])
    pontas = "".join(f'<text x="{u:.1f}" y="{fim + 15}">{t}</text>'
                     for u, t in zip(tela([0, m - 1], [0, 0])[0], "𝑎𝑏"))
    return (f'<svg viewBox="0 0 {L} {A_BAIXO}" role="img" aria-label="Base '
            f'de B-splines de grau {grau} com {m} nós">'
            f'<path d="{grade}" stroke="#B9D3C5" stroke-width="1.6"/>'
            '<g font-family="Cambria Math" font-style="italic" '
            f'font-size="15" text-anchor="middle" fill="{TINTA}">{pontas}</g>'
            f'<path d="M{MX} 2V{fim}H{L - MX}" fill="none" '
            'stroke="#98A0B0" stroke-width="1.5"/>'
            f'<path d="{fundo}" fill="none" stroke="#6FA98B" '
            'stroke-width="1.7" stroke-linejoin="round"/>'
            f'<path d="{degrau}" fill="none" stroke="{VERDE}" '
            'stroke-width="1.4" stroke-dasharray="4 3"/>'
            f'<path d="{destaque}" fill="none" stroke="{VERDE}" '
            'stroke-width="3.4" stroke-linejoin="round"/></svg>')


def paineis_soma(x, y, m=12, foco=4):
    """Desenha os dados com a base, as contribuições e a soma."""
    alto, fim = 400, 392
    modelo = BSplineRegression(3, m)
    modelo.fit(x, y)
    g = np.linspace(x[0], x[-1] - 1e-9, 700)
    base = modelo._basis(g)
    contrib = base * modelo.gamma
    print("Coeficientes", np.round(modelo.gamma, 2))

    def tela(a, b):
        return (MX + 6 + np.asarray(a) * (L - 2 * MX - 12),
                fim - (np.asarray(b) + 0.75) / 2.9 * (fim - 6))

    def linha(a, b):
        return "M" + "L".join(f"{u:.1f} {v:.1f}" for u, v in zip(*tela(a, b)))

    def funcoes(valores):
        fundo = destaque = ""
        for j, v in enumerate(valores.T):
            vis = base[:, j] > 0
            if j == foco:
                destaque = linha(g[vis], v[vis])
            else:
                fundo += linha(g[vis], v[vis])
        return (f'<path d="{fundo}" fill="none" stroke="#6FA98B" '
                'stroke-width="2.2"/>'
                f'<path d="{destaque}" fill="none" stroke="{VERDE}" '
                'stroke-width="4.6"/>')

    pts = "".join(f'<circle cx="{u:.1f}" cy="{v:.1f}" r="3.6"/>'
                  for u, v in zip(*tela(x, y)))
    zero = tela(0, 0)[1]
    soma = (f'<path d="{linha(g, curva(g))}" fill="none" stroke="{TINTA}" '
            'stroke-width="2.4" stroke-dasharray="8 6"/>'
            f'<path d="{linha(g, contrib.sum(axis=1))}" fill="none" '
            f'stroke="{VERDE}" stroke-width="4.6"/>')
    quadros = (("Dados e base", funcoes(base)),
               ("Contribuições", funcoes(contrib)), ("Soma", soma))
    return [
        f'<svg viewBox="0 0 {L} {alto}" role="img" aria-label="{nome}, '
        f'dados simulados"><path d="M{MX} {zero:.1f}H{L - MX}" '
        'stroke="#C9CFDA" stroke-width="1.5"/>'
        f'<path d="M{MX} 2V{fim}H{L - MX}" fill="none" stroke="#98A0B0" '
        f'stroke-width="2"/><g fill="{CINZA}" fill-opacity=".5">{pts}</g>'
        f'{desenho}</svg>' for nome, desenho in quadros]


def painel_penal(x, y, peso, m=50, r=2):
    """Desenha o P-spline cúbico de m nós para um valor da penalização."""
    alto, fim = A, BASE + 4
    modelo = PSplineRegression(3, m, peso, r)
    modelo.fit(x, y)
    g = np.linspace(x[0], x[-1] - 1e-9, 900)

    def tela(a, b):
        return (MX + 6 + np.asarray(a) * (L - 2 * MX - 12),
                fim - (np.asarray(b) + 0.75) / 2.9 * (fim - 6))

    def linha(b):
        return "M" + "L".join(f"{u:.1f} {v:.1f}" for u, v in zip(*tela(g, b)))

    pts = "".join(f'<circle cx="{u:.1f}" cy="{v:.1f}" r="3"/>'
                  for u, v in zip(*tela(x, y)))
    return (f'<svg viewBox="0 0 {L} {alto}" role="img" aria-label="P-spline '
            f'com {m} nós e penalização {peso:g}, dados simulados">'
            f'<path d="M{MX} 2V{fim}H{L - MX}" fill="none" stroke="#98A0B0" '
            f'stroke-width="1.5"/><g fill="{CINZA}" '
            f'fill-opacity=".6">{pts}</g>'
            f'<path d="{linha(curva(g))}" fill="none" stroke="{TINTA}" '
            'stroke-width="1.8" stroke-dasharray="6 5"/>'
            f'<path d="{linha(modelo.predict(g))}" fill="none" '
            f'stroke="{VERDE}" stroke-width="3.2" '
            'stroke-linejoin="round"/></svg>')


def main():
    """Grava os dois painéis em um fragmento SVG cada."""
    rng = np.random.default_rng(3)
    x = np.sort(rng.uniform(0, 1, N_PONTOS))
    y = curva(x) + rng.normal(0, 0.14, x.size)
    destino = Path(sys.argv[1])
    y_lin = reta(x) + rng.normal(0, 0.2, x.size)
    paineis = {
        "rls_bom": (y_lin, SimpleLinearRegression(), reta, "Reta ajustada"),
        "rls_ruim": (y, SimpleLinearRegression(), curva, "Reta ajustada"),
        "pol4": (y, PolynomialRegression(4), curva, "Polinômio de grau 4"),
        "pol11": (y, PolynomialRegression(11), curva,
                  "Polinômio de grau 11"),
    }
    for nome, (resp, modelo, real, rotulo) in paineis.items():
        (destino / f"{nome}.svg").write_text(
            painel(x, resp, modelo, real, rotulo), encoding="utf-8")
    quadros = ((12, False), (12, True), (5, True), (50, True))
    for i, (m, unido) in enumerate(quadros, 1):
        (destino / f"spl{i}.svg").write_text(
            painel_spline(x, y, m, unido), encoding="utf-8")
    for grau in range(4):
        (destino / f"base{grau}.svg").write_text(
            painel_base(grau), encoding="utf-8")
    for i, svg in enumerate(paineis_soma(x, y), 1):
        (destino / f"soma{i}.svg").write_text(svg, encoding="utf-8")
    for i, peso in enumerate((0, 1), 1):
        (destino / f"penal{i}.svg").write_text(
            painel_penal(x, y, peso), encoding="utf-8")


if __name__ == "__main__":
    main()
