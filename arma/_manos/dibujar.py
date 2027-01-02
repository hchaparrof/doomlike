"""Guantes de buzo, comunes a todas las armas.   python arma/_manos/dibujar.py
Dibujados en un lienzo de 256 alrededor del punto de agarre (128, 128)."""
from pathlib import Path

D = Path(__file__).parent / "partes"
CUERO, SOMBRA, LINEA = "#8d6c3f", "#5d4527", "#1d1308"


def svg(n, cuerpo):
    (D / f"{n}.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512" '
                                f'viewBox="0 0 256 256">{cuerpo}</svg>\n', encoding="utf-8")


def forma(d, color, ancho=1.6):
    return f'<path d="{d}" fill="{color}" stroke="{LINEA}" stroke-width="{ancho}"/>'


def costura(d):
    return f'<path d="{d}" fill="none" stroke="{SOMBRA}" stroke-width="2"/>'


# dedos que rodean el frente de la empuñadura (asoman por la izquierda)
svg("dedos", "".join(forma(f"M{128} {108 + i * 17} Q{96 + i * 2} {102 + i * 17} {90 + i * 3} {115 + i * 17} "
                           f"Q{93 + i * 3} {128 + i * 17} {128} {124 + i * 17} Z", CUERO) for i in range(3)))
# dorso y palma, por el lado derecho y detrás
svg("palma", forma("M140 108 Q166 106 172 128 Q182 158 176 184 L138 190 Q122 170 126 146 Q142 134 140 108 Z", CUERO)
    + costura("M149 116 Q165 140 166 176 M139 146 Q152 154 153 182"))
svg("pulgar", forma("M142 150 Q128 140 119 118 Q112 101 101 101 Q91 106 96 118 Q105 141 123 165 Q136 172 142 150 Z", CUERO)
    + costura("M104 110 Q116 140 134 158"))
# manga del traje y puño de latón, hacia abajo y la derecha
svg("antebrazo", forma("M136 178 L178 170 L256 232 L256 256 L168 256 Z", "#56664c", 2)
    + "".join(f'<path d="M{154 + i * 20} {204 + i * 14} q18 -18 40 -16" fill="none" stroke="#37422d" stroke-width="6"/>'
              for i in range(3))
    + forma("M128 174 Q152 158 184 166 L190 186 Q160 186 136 198 Z", "#b08a47")
    + "".join(f'<circle cx="{x}" cy="{y}" r="3" fill="#f0d48c" stroke="{LINEA}"/>'
              for x, y in ((141, 182), (157, 175), (176, 174))))
