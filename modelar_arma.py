"""Modela un arma con cajas y cilindros en 3D y la proyecta a piezas SVG vistas desde atrás.
Cada pieza sale con su dibujo (x.svg) y sus normales reales (x_n.svg).
Cámara: x derecha, y abajo, z al frente. Pantalla de referencia 960×600."""
from pathlib import Path

import numpy as np

F = 600.0                              # focal en la pantalla de referencia
LUZ = np.array([-0.45, -0.75, -0.5])
LUZ = LUZ / np.linalg.norm(LUZ)


def uni(v):
    return v / np.linalg.norm(v)


class Modelo:
    def __init__(self, origen, tam, atras, frente):
        self.origen, self.k = np.array(origen, float), 256 / tam
        self.r = np.array(atras, float)
        self.w = uni(np.array(frente, float) - self.r)             # a lo largo del cañón
        self.u = uni(np.array([1.0, 0, 0]) - self.w * self.w[0])   # derecha
        self.d = np.cross(self.w, self.u)                          # abajo
        self.piezas = {}

    def p(self, a, der=0.0, aba=0.0):
        """Punto del arma: a metros desde la parte de atrás."""
        return self.r + self.w * a + self.u * der + self.d * aba

    def lienzo(self, q):
        ref = np.array([480, 300]) + F * q[:2] / q[2]
        return (ref - self.origen) * self.k

    def cara(self, pieza, puntos, color, borde=True):
        q = np.array(puntos)
        n = np.cross(q, np.roll(q, -1, axis=0)).sum(axis=0)     # Newell
        if np.linalg.norm(n) < 1e-9:                            # cara sin área
            return
        n = uni(n)
        centro = q.mean(axis=0)
        eje = self._centro
        if n @ (centro - eje) < 0:
            n = -n
        if n @ centro >= 0:            # mira hacia el otro lado: no se ve
            return
        self.piezas.setdefault(pieza, []).append((centro[2], [self.lienzo(x) for x in q], n, color, borde))

    def prisma(self, pieza, color, a0, a1, forma0, forma1=None):
        """forma = [(derecha, abajo), ...] en la sección de atrás y la de delante."""
        forma1 = forma1 or forma0
        v0 = [self.p(a0, *c) for c in forma0]
        v1 = [self.p(a1, *c) for c in forma1]
        self._centro = np.mean(v0 + v1, axis=0)
        n = len(v0)
        for i in range(n):
            j = (i + 1) % n
            self.cara(pieza, [v0[i], v0[j], v1[j], v1[i]], color, n <= 8)
        self.cara(pieza, v0, color)
        self.cara(pieza, v1, color)

    def caja(self, pieza, color, a0, a1, der0, der1, aba0, aba1, chaflan=0.0):
        c = chaflan
        forma = [(der0 + c, aba0), (der1 - c, aba0), (der1, aba0 + c), (der1, aba1 - c),
                 (der1 - c, aba1), (der0 + c, aba1), (der0, aba1 - c), (der0, aba0 + c)]
        self.prisma(pieza, color, a0, a1, forma)

    def tubo(self, pieza, color, a0, a1, der, aba, radio, lados=16):
        t = np.linspace(0, 6.283185307, lados, endpoint=False)
        self.prisma(pieza, color, a0, a1, [(der + radio * np.cos(x), aba + radio * np.sin(x)) for x in t])

    def guardar(self, carpeta, nombre, extra=""):
        caras = sorted(self.piezas.get(nombre, []), key=lambda c: -c[0])
        color, normal = [], []
        for _, pts, n, base, borde in caras:
            d = " ".join(f"{x:.2f},{y:.2f}" for x, y in pts)
            tono = 0.5 + 0.7 * max(n @ LUZ, 0)
            c = "#" + "".join(f"{min(255, int(v * tono)):02x}" for v in base)
            trazo = "#120e0a" if borde else c
            color.append(f'<polygon points="{d}" fill="{c}" stroke="{trazo}" stroke-width="{0.7 if borde else 0.4}"/>')
            m = np.array([n[0], -n[1], -n[2]]) * 0.5 + 0.5
            h = "#" + "".join(f"{int(v * 255):02x}" for v in m)
            normal.append(f'<polygon points="{d}" fill="{h}" stroke="{h}" stroke-width="0.8"/>')
        escribir(carpeta / f"{nombre}.svg", "".join(color) + extra)
        escribir(carpeta / f"{nombre}_n.svg", "".join(normal))


def escribir(archivo, cuerpo):
    Path(archivo).write_text('<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512" '
                             f'viewBox="0 0 256 256">{cuerpo}</svg>\n', encoding="utf-8")
