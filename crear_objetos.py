"""Imágenes de los objetos (color y normales).   python crear_objetos.py"""
from pathlib import Path

import numpy as np
import pygame

CARPETA = Path(__file__).parent / "textures" / "sprites"
rng = np.random.default_rng(7)
# u: -1..1 a lo ancho; v: 0 (suelo) .. 1 (arriba)
U, V = np.meshgrid((np.arange(64) + 0.5) / 32 - 1, 1 - (np.arange(64) + 0.5) / 64)


def ruido(n):
    """Ruido por bloques de 64/n píxeles."""
    return np.kron(rng.random((n, n)), np.ones((64 // n, 64 // n)))


class Lienzo:
    def __init__(self):
        self.h = np.full((64, 64), -1.0)
        self.col = np.zeros((64, 64, 3))
        self.n = np.zeros((64, 64, 3))

    def poner(self, dentro, alto, color, nx, ny, nz):
        m = dentro & (alto > self.h)
        self.h = np.where(m, alto, self.h)
        self.col[m] = np.broadcast_to(color, (64, 64, 3))[m]
        self.n[m] = np.dstack(np.broadcast_arrays(nx, ny, nz))[m]

    def bola(self, cu, cv, ru, rv, color, alza=0.0):
        x, y = (U - cu) / ru, (V - cv) / rv
        z = np.sqrt(np.clip(1 - x * x - y * y, 0, 1))
        self.poner(x * x + y * y < 1, z + alza, color, x, y, z)

    def vara(self, a, b, r, color, alza=0.0):
        """Cápsula; en unidades de (u, v*2) para que el grosor sea parejo."""
        p = np.dstack([U, V * 2])
        a, e = np.array([a[0], a[1] * 2.0]), np.array([b[0] - a[0], (b[1] - a[1]) * 2.0])
        t = np.clip((p - a) @ e / (e @ e), 0, 1)
        d = (p - a - t[..., None] * e) / r
        r2 = (d ** 2).sum(axis=2)
        z = np.sqrt(np.clip(1 - r2, 0, 1))
        self.poner(r2 < 1, z + alza, color, d[..., 0], d[..., 1], z)

    def torno(self, perfil, v0, v1, color, anillos=0.0, alza=0.0):
        """Cuerpo de revolución: perfil(t) = radio a la altura t (0..1)."""
        t = np.clip((V - v0) / (v1 - v0), 0, 1)
        r = np.broadcast_to(perfil(t), t.shape)
        x = U / r
        z = np.sqrt(np.clip(1 - x * x, 0, 1))
        ny = -np.gradient(r, axis=0) * -12 + anillos * np.sin(t * 40)
        self.poner((np.abs(x) < 1) & (V >= v0) & (V <= v1), z + alza, color, x, ny, z + 0.15)

    def boca(self, cv, ru, rv, color, alza=2.0):
        """Labio grueso con hueco oscuro."""
        x, y = U / ru, (V - cv) / rv
        d = np.sqrt(x * x + y * y)
        lado = (d - 0.8) / 0.25
        self.poner(d < 0.6, alza - 0.1, color * 0.0 + 0.04 + 0.12 * np.dstack([d] * 3), 0 * x, 0 * x, 1 + 0 * x)
        self.poner(np.abs(lado) < 1, alza + 0 * x, color * 1.25, x * lado, y * lado, 0.7 + 0 * x)

    def guardar(self, nombre, grano=0.3, poros=0.0):
        m = self.h >= 0
        col = self.col * (1 - grano / 2 + grano * ruido(32))[..., None]
        n = self.n.copy()
        if poros:
            hoyo = (ruido(32) > 0.8) & m
            col[hoyo] *= 0.45
            n[..., :2] += poros * (np.dstack([ruido(32), ruido(32)]) - 0.5)
        n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-6)
        borde = m & (self.n[..., 2] < 0.35)
        col[borde] *= 0.55                                  # contorno oscuro
        col *= (0.55 + 0.45 * np.clip(V / 0.2, 0, 1))[..., None]
        CARPETA.mkdir(parents=True, exist_ok=True)
        for sufijo, rgb in (("", col * 255), ("#n", (n * 0.5 + 0.5) * 255)):
            datos = np.dstack([np.clip(rgb, 0, 255), m * 255]).astype(np.uint8)
            img = pygame.image.frombytes(datos.tobytes(), (64, 64), "RGBA")
            pygame.image.save(img, str(CARPETA / f"{nombre}{sufijo}.png"))


def c(r, g, b):
    return np.array([r, g, b]) / 255


def crear():
    bronce, madera, hierro, verdin = c(112, 100, 72), c(128, 86, 46), c(82, 84, 90), c(62, 130, 108)
    # esponja: un tubo (el objeto junta varios)
    l = Lienzo()
    l.torno(lambda t: 0.42 + 0.2 * t + 0.07 * np.sin(t * 13), 0.0, 0.88, c(232, 160, 38), 0.35)
    l.boca(0.87, 0.74, 0.11, c(240, 176, 50))
    l.guardar("obj_esponja_tubo", 0.28, 0.9)
    # esponja barril gigante, con costillas
    l = Lienzo()
    costillas = c(150, 62, 74) * (0.75 + 0.45 * np.abs(np.sin(np.arcsin(np.clip(U, -1, 1)) * 8)))[..., None]
    l.torno(lambda t: 0.62 + 0.34 * np.sin(t * 2.7), 0.0, 0.84, costillas, 0.25)
    l.boca(0.84, 0.82, 0.15, c(172, 80, 90))
    l.guardar("obj_esponja_barril", 0.3, 1.0)
    # balde de madera con flejes, asa y percebes
    l = Lienzo()
    duelas = madera * (0.7 + 0.5 * (np.abs(np.sin(np.arcsin(np.clip(U / 0.8, -1, 1)) * 9)) ** 0.3))[..., None]
    l.torno(lambda t: 0.62 + 0.18 * t, 0.0, 0.62, duelas)
    for v in (0.1, 0.48):
        l.torno(lambda t: 0.66 + 0.18 * (v / 0.62), v, v + 0.08, hierro, alza=0.3)
    l.boca(0.62, 0.84, 0.09, madera)
    for a, b in (((-0.75, 0.62), (-0.45, 0.92)), ((-0.45, 0.92), (0.45, 0.92)), ((0.45, 0.92), (0.75, 0.62))):
        l.vara(a, b, 0.06, hierro, 2.5)
    for u, v, r in ((-0.4, 0.22, 0.13), (-0.22, 0.14, 0.09), (0.45, 0.36, 0.08)):
        l.bola(u, v, r, r / 2, c(190, 184, 150), 2)
        l.bola(u, v, r / 3, r / 6, c(40, 26, 20), 3)
    l.guardar("obj_balde")
    # ánfora volcada de pie
    l = Lienzo()
    l.torno(lambda t: np.interp(t, [0, 0.1, 0.45, 0.72, 0.86, 1], [0.2, 0.42, 0.66, 0.3, 0.2, 0.34]), 0.0, 0.92,
            c(176, 98, 60), 0.1)
    l.boca(0.91, 0.36, 0.07, c(186, 108, 68))
    for s in (-1, 1):
        l.vara((s * 0.24, 0.8), (s * 0.55, 0.7), 0.08, c(160, 88, 54), 1)
        l.vara((s * 0.55, 0.7), (s * 0.5, 0.52), 0.08, c(160, 88, 54), 1)
    l.guardar("obj_anfora", 0.4, 0.7)
    # ancla oxidada
    l = Lienzo()
    oxido = np.where((ruido(16) > 0.6)[..., None], c(146, 84, 42), hierro)
    l.vara((0, 0.14), (0, 0.84), 0.13, oxido)
    l.vara((-0.42, 0.72), (0.42, 0.72), 0.09, oxido, 0.3)
    for a in np.linspace(0, 6.28, 12, endpoint=False):
        l.bola(0.19 * np.cos(a), 0.9 + 0.075 * np.sin(a), 0.08, 0.04, oxido)
    for s in (-1, 1):
        l.vara((0, 0.1), (s * 0.5, 0.14), 0.13, oxido)
        l.vara((s * 0.5, 0.14), (s * 0.78, 0.36), 0.11, oxido)
        l.vara((s * 0.78, 0.36), (s * 0.62, 0.34), 0.09, oxido)
    l.guardar("obj_ancla", 0.45, 0.6)
    # cañón: rodaja del tubo, rueda y cureña
    l = Lienzo()
    l.bola(0, 0.5, 0.96, 0.48, np.where((ruido(16) > 0.68)[..., None], verdin, bronce))
    l.guardar("obj_canon_tubo", 0.3, 0.4)
    l = Lienzo()
    for a in np.linspace(0, 6.28, 8, endpoint=False):
        l.vara((0, 0.5), (0.72 * np.cos(a), 0.5 + 0.36 * np.sin(a)), 0.1, madera)
    for a in np.linspace(0, 6.28, 40, endpoint=False):
        l.bola(0.8 * np.cos(a), 0.5 + 0.4 * np.sin(a), 0.17, 0.085, madera * 0.85, 0.2)
    l.bola(0, 0.5, 0.24, 0.12, hierro, 1)
    l.guardar("obj_canon_rueda")
    l = Lienzo()
    l.torno(lambda t: 0.9 - 0.3 * t, 0.0, 0.7, madera * (0.75 + 0.35 * (np.sin(V * 34) > -0.7))[..., None])
    l.guardar("obj_canon_cuna")


if __name__ == "__main__":
    crear()
    print("Objetos creados en", CARPETA)
