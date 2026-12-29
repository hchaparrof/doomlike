"""Sprites provisionales de los crustáceos.   python crear_sprites.py"""
from pathlib import Path

CARPETA = Path(__file__).parent / "textures" / "sprites"
COLORES = ["#e8846a", "#b8383c", "#5a3f9e"]         # rango 0, 1, 2


def elipse(x, y, rx, ry, giro=0):
    return f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" transform="rotate({giro} {x} {y})"/>'


def patas(y, ancho, n=3):
    d = " ".join(f"M {32 - s * ancho} {y + 4 * i} l {-s * 9} 5 l {-s * 2} 9"
                 for i in range(n) for s in (-1, 1))
    return f'<path d="{d}" fill="none" stroke-width="3"/>'


def pinza(x, y, r, lado):
    return elipse(x, y, r, r * 1.3, lado * 25) + f'<path d="M {x} {y - r * 1.5} l {lado * 3} {r} l {-lado * 6} 0 Z" fill="#101010" stroke="none"/>'


def antenas(y, largo):
    return f'<path d="M 28 {y} Q 12 {y - largo} 4 {y - largo + 8} M 36 {y} Q 52 {y - largo} 60 {y - largo + 8}" fill="none" stroke-width="2"/>'


CUERPOS = {     # (forma, altura de los ojos)
    "camaron":   (antenas(28, 24) + patas(44, 9) + elipse(32, 40, 12, 17) + elipse(32, 55, 9, 7) + elipse(32, 26, 9, 9), 25),
    "pistola":   (antenas(26, 20) + patas(46, 9) + elipse(32, 42, 12, 17) + elipse(32, 26, 9, 9) + pinza(50, 34, 11, 1) + pinza(18, 46, 4, -1), 25),
    "cangrejo":  (patas(44, 20) + elipse(36, 45, 24, 14) + pinza(12, 36, 12, -1) + pinza(56, 46, 5, 1), 36),
    "ermitano":  (patas(46, 14) + elipse(32, 30, 20, 20) + elipse(32, 50, 12, 9) + pinza(14, 52, 6, -1) + pinza(50, 52, 6, 1), 47),
    "langosta":  (antenas(24, 22) + patas(40, 12, 4) + elipse(32, 40, 13, 19) + elipse(32, 57, 15, 6) + elipse(32, 23, 11, 10), 22),
    "bogavante": (antenas(24, 18) + patas(46, 14) + elipse(32, 43, 15, 20) + pinza(11, 28, 10, -1) + pinza(53, 28, 10, 1) + elipse(32, 25, 12, 10), 23),
    "jefe":      (antenas(20, 18) + patas(42, 20, 4) + elipse(32, 42, 22, 21) + pinza(9, 22, 9, -1) + pinza(55, 22, 9, 1), 30),
}


def svg(cuerpo):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64">{cuerpo}</svg>\n'


def crear():
    CARPETA.mkdir(parents=True, exist_ok=True)
    for tipo, (forma, ojo) in CUERPOS.items():
        ojos = lambda c: f'<circle cx="28" cy="{ojo}" r="2.5" fill="{c}"/><circle cx="36" cy="{ojo}" r="2.5" fill="{c}"/>'
        for rango, color in enumerate(COLORES):
            g = lambda relleno, borde: f'<g fill="{relleno}" stroke="{borde}" stroke-width="1.5">{forma}</g>'
            roca = f'<g fill="#7a7468" stroke="#4a463e" stroke-width="2">{elipse(32, 46, 22, 17)}{elipse(26, 36, 11, 9)}</g>'
            estados = dict(
                quieto=g(color, color) + ojos("#101010"),
                ataca=g(color, "#ffd020") + ojos("#ff2010"),
                dolor=g("#f4dcd8", "#f4dcd8") + ojos("#400000"),
                muerto=f'<g transform="translate(0 44) scale(1 0.3)">{g(color, color)}</g>',
                oculto=roca + (f'<circle cx="30" cy="48" r="1.5" fill="{color}"/>'))
            for estado, dibujo in estados.items():
                (CARPETA / f"{tipo}{rango}_{estado}.svg").write_text(svg(dibujo), encoding="utf-8")


if __name__ == "__main__":
    crear()
    print("Sprites creados en", CARPETA)
