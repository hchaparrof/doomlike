"""Navegación y comportamiento. Lógica pura: solo usa level.a / level.b."""
import heapq
import math
from dataclasses import dataclass

import numpy as np

from world import collide

CELDA = 0.25
CLARO = 0.35                # distancia mínima del centro al eje de una pared


@dataclass(frozen=True)
class Tipo:
    vida: int
    vel: float
    alcance: float          # distancia a la que ataca
    dano: int
    aviso: float            # segundos de preparación: la ventana para esquivar
    pausa: float
    alto: float
    radio: float = 0.3      # para recibir impactos
    proyectil: float = 0.0  # velocidad; 0 = golpe o disparo instantáneo
    huye: float = 0.0       # retrocede si el jugador está más cerca que esto


TIPOS = {
    "bruto":     Tipo(60, 2.2, 0.9, 12, 0.35, 0.6, 0.75),
    "tirador":   Tipo(40, 1.6, 7.0, 8, 0.70, 1.2, 0.70, huye=2.5),
    "escupidor": Tipo(50, 1.3, 8.0, 15, 0.60, 1.5, 0.65, proyectil=4.5, huye=3.0),
    "jefe":      Tipo(400, 1.5, 9.0, 18, 0.60, 0.9, 0.95, radio=0.45, proyectil=5.5),
}


def cruz(u, v):
    return u[..., 0] * v[..., 1] - u[..., 1] * v[..., 0]


def toque_pared(level, p, q):
    """Fracción t (0..1) del primer cruce del segmento pq con una pared, o None."""
    r, s, w = q - p, level.b - level.a, level.a - p
    den = cruz(r, s)
    ok = np.abs(den) > 1e-12
    den = np.where(ok, den, 1.0)
    t, k = cruz(w, s) / den, cruz(w, r) / den
    m = ok & (t >= 0) & (t <= 1) & (k >= 0) & (k <= 1)
    m &= np.array([n != "vacio" for n in getattr(level, "material", [None] * len(level.a))])
    return float(t[m].min()) if m.any() else None


def se_ven(level, p, q):
    return toque_pared(level, p, q) is None


class Malla:
    """Rejilla transitable y campo de distancias hacia el jugador (compartido)."""

    def __init__(self, level):
        alto = np.vstack([level.a, level.b]).max(axis=0)
        self.w, self.h = (np.ceil(alto / CELDA).astype(int) + 1).tolist()
        x, y = np.meshgrid(np.arange(self.w), np.arange(self.h), indexing="ij")
        p = (np.stack([x, y], -1) + 0.5) * CELDA
        cerca = np.full((self.w, self.h), np.inf)
        for a, b in zip(level.a, level.b):
            e = b - a
            t = np.clip((p - a) @ e / max(e @ e, 1e-12), 0, 1)
            cerca = np.minimum(cerca, np.linalg.norm(p - a - t[..., None] * e, axis=-1))
        self.libre = cerca >= CLARO
        self.meta, self.dist = None, None

    def celda(self, p):
        return (int(np.clip(p[0] / CELDA, 0, self.w - 1)), int(np.clip(p[1] / CELDA, 0, self.h - 1)))

    def vecinas(self, c):
        x, y = c
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            i, j = x + dx, y + dy
            if not (0 <= i < self.w and 0 <= j < self.h and self.libre[i, j]):
                continue
            if dx and dy and not (self.libre[i, y] and self.libre[x, j]):
                continue                                    # no cortar esquinas
            yield (i, j), CELDA * (1.414 if dx and dy else 1.0)

    def actualizar(self, jugador):
        """Dijkstra desde el jugador; solo cuando cambia de celda."""
        meta = self.celda(jugador)
        if meta == self.meta:
            return
        self.meta = meta
        dist = np.full((self.w, self.h), np.inf)
        dist[meta] = 0
        cola = [(0.0, meta)]
        while cola:
            d, c = heapq.heappop(cola)
            if d > dist[c]:
                continue
            for n, paso in self.vecinas(c):
                if d + paso < dist[n]:
                    dist[n] = d + paso
                    heapq.heappush(cola, (d + paso, n))
        self.dist = dist

    def siguiente(self, p, alejarse=False):
        """Centro de la celda vecina que acerca (o aleja) del jugador."""
        c = self.celda(p)
        opciones = [n for n, _ in self.vecinas(c) if np.isfinite(self.dist[n])]
        if not opciones:
            return None
        n = (max if alejarse else min)(opciones, key=lambda n: self.dist[n])
        return (np.array(n) + 0.5) * CELDA


class Enemigo:
    def __init__(self, tipo, pos, escala_vida=1.0):
        self.tipo, self.t = tipo, TIPOS[tipo]
        self.pos = np.array(pos, float)
        self.vida = self.vida_max = int(self.t.vida * escala_vida)
        self.estado, self.reloj, self.sprite = "dormido", 0.0, None

    @property
    def vivo(self):
        return self.estado != "muerto"

    def herir(self, dano):
        if not self.vivo:
            return
        self.vida -= dano
        if self.vida <= 0:
            self.estado = "muerto"
        elif self.tipo != "jefe":
            self.estado, self.reloj = "dolor", 0.2      # interrumpe su ataque
        elif self.estado == "dormido":
            self.estado = "persigue"

    def actualizar(self, dt, level, malla, jugador, golpear, disparar):
        if not self.vivo:
            return
        delta = jugador - self.pos
        dist = float(np.linalg.norm(delta))
        visto = se_ven(level, self.pos, jugador)
        self.reloj -= dt
        if self.estado == "dormido":
            if visto and dist < 10:
                self.estado, self.reloj = "persigue", 0.5
        elif self.estado == "dolor":
            if self.reloj <= 0:
                self.estado = "persigue"
        elif self.estado == "ataca":                    # quieto mientras avisa
            if self.reloj <= 0:
                if self.t.proyectil:
                    disparar(self, delta / max(dist, 1e-6))
                elif visto and dist <= self.t.alcance + 0.3:
                    golpear(self.t.dano)
                self.estado, self.reloj = "recupera", self.t.pausa
        else:                                           # persigue o recupera
            huir = visto and dist < self.t.huye
            if self.estado == "recupera" and self.reloj <= 0:
                self.estado = "persigue"
            if self.estado == "persigue" and self.reloj <= 0 and visto and dist <= self.t.alcance:
                self.estado, self.reloj = "ataca", self.t.aviso
            elif huir or not visto or dist > (self.t.alcance * 0.7 if self.t.huye else 0.6):
                destino = malla.siguiente(self.pos, huir)
                if destino is not None:
                    v = destino - self.pos
                    n = np.linalg.norm(v)
                    if n > 1e-6:
                        self.pos = collide(level, self.pos + v / n * min(self.t.vel * dt, n))
