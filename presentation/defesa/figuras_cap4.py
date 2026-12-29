"""Gera os SVGs do capítulo 4: histograma, boxplot e dispersão.

Dados da desnutrição infantil na Zâmbia, distrito 89 (pasta dados/).
Uso: python figuras_cap4.py <pasta de saída>.
"""
import sys
from pathlib import Path

import numpy as np

DADOS = Path(__file__).resolve().parents[2] / "dados/zambia_distrito89.csv"
LARANJA, CLARO, CINZA = "#A8470F", "#F3D9C8", "#98A0B0"
GRADE, TINTA = "#E6E8EC", "#5C6675"
A, TOPO, BASE, ESQ = 270, 10, 218, 44
Z0, Z1 = -5, 4.4


def linear(v, de, para):
    """Leva v do intervalo de para o intervalo para."""
    return para[0] + (v - de[0]) / (de[1] - de[0]) * (para[1] - para[0])


def texto(x, y, conteudo, ancora="middle"):
    """Escreve um rótulo de eixo."""
    if not isinstance(conteudo, str):
        conteudo = str(conteudo).replace("-", "−")
    return (f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{ancora}" '
            f'font-size="17" fill="{TINTA}">{conteudo}</text>')


def moldura(larg, rotulo, corpo, marcas_y, eixo_y, marcas_x=(), eixo_x=None,
            nome_x=""):
    """Desenha grade, eixos e rótulos em volta do corpo do gráfico."""
    dir_ = larg - 12
    s = ""
    for v in marcas_y:
        y = linear(v, eixo_y, (BASE, TOPO))
        s += (f'<path d="M{ESQ} {y:.1f}H{dir_}" stroke="{GRADE}"/>'
              + texto(ESQ - 8, y + 6, v, "end"))
    for v in marcas_x:
        s += texto(linear(v, eixo_x, (ESQ, dir_)), BASE + 21, v)
    return (f'<svg viewBox="0 0 {larg} {A}" role="img" '
            f'aria-label="{rotulo}">{s}{corpo}'
            f'<path d="M{ESQ} {TOPO}V{BASE}H{dir_}" fill="none" '
            f'stroke="{CINZA}" stroke-width="1.5"/>'
            + texto((ESQ + dir_) / 2, BASE + 44, nome_x) + "</svg>")


def histograma(z, larg=375):
    """Número de crianças por faixa de meio ponto do Z-score."""
    faixas = np.arange(-4.5, 4.1, 0.5)
    corpo = ""
    for ini, n in zip(faixas, np.histogram(z, faixas)[0]):
        if n:
            a = linear(ini, (Z0, Z1), (ESQ, larg - 12))
            b = linear(ini + 0.5, (Z0, Z1), (ESQ, larg - 12))
            y = linear(n, (0, 25), (BASE, TOPO))
            corpo += (f'<rect x="{a + 1:.1f}" y="{y:.1f}" '
                      f'width="{b - a - 2:.1f}" height="{BASE - y:.1f}" '
                      f'fill="{LARANJA}"/>')
    return moldura(larg, "Histograma do Z-score", corpo, (0, 10, 20),
                   (0, 25), (-4, -2, 0, 2, 4), (Z0, Z1), "Z-score")


def boxplot(z, larg=275):
    """Boxplot do Z-score, com bigodes de 1,5 distância interquartil."""
    def y(v):
        return linear(v, (Z0, Z1), (BASE, TOPO))
    q1, med, q3 = np.percentile(z, [25, 50, 75])
    lim = 1.5 * (q3 - q1)
    fora = (z < q1 - lim) | (z > q3 + lim)
    mi, ma = z[~fora].min(), z[~fora].max()
    c = (ESQ + larg - 12) / 2
    corpo = (f'<g stroke="{LARANJA}" stroke-width="2.2" fill="none">'
             f'<path d="M{c} {y(mi):.1f}V{y(q1):.1f}M{c} {y(q3):.1f}'
             f'V{y(ma):.1f}M{c - 20} {y(mi):.1f}h40M{c - 20} {y(ma):.1f}h40"/>'
             f'<rect x="{c - 40}" y="{y(q3):.1f}" width="80" '
             f'height="{y(q1) - y(q3):.1f}" fill="{CLARO}"/>'
             f'<path d="M{c - 40} {y(med):.1f}h80" stroke-width="4"/>')
    corpo += "".join(f'<circle cx="{c}" cy="{y(v):.1f}" r="5"/>'
                     for v in z[fora]) + "</g>"
    print("mediana", med, "atípicas", z[fora])
    return moldura(larg, "Boxplot do Z-score", corpo, (-4, -2, 0, 2, 4),
                   (Z0, Z1), nome_x="Z-score")


def dispersao(x, z, larg=465):
    """Z-score em função da idade."""
    pts = "".join(
        f'<circle cx="{linear(a, (0, 60), (ESQ, larg - 12)):.1f}" '
        f'cy="{linear(b, (Z0, Z1), (BASE, TOPO)):.1f}" r="4"/>'
        for a, b in zip(x, z))
    corpo = f'<g fill="{LARANJA}" fill-opacity=".6">{pts}</g>'
    return moldura(larg, "Z-score em função da idade", corpo,
                   (-4, -2, 0, 2, 4), (Z0, Z1), (0, 20, 40, 60), (0, 60),
                   "Idade (meses)")


def main():
    """Grava os três gráficos."""
    x, z = np.genfromtxt(DADOS, delimiter=",", skip_header=1).T
    destino = Path(sys.argv[1])
    for nome, svg in (("hist", histograma(z)), ("box", boxplot(z)),
                      ("disp", dispersao(x, z))):
        (destino / f"{nome}.svg").write_text(svg, encoding="utf-8")


if __name__ == "__main__":
    main()
