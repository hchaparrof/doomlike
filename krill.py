"""Bancos de krill: se mueven y chocan en CPU; la nube la dibuja la GPU."""
import math

import numpy as np

from enemigos import se_ven
from world import move

PASEO, HUIDA = 0.45, 2.2        # m/s (el jugador anda a 3)
AGARRE = 0.65                   # metros para atraparlo
POR_SEGUNDO = 6.0               # krill que recoges mientras estás dentro


class Banco:
    def __init__(self, pos, cantidad, rng):
        self.pos, self.rng = np.array(pos, float), rng
        self.cantidad = self.total = cantidad
        self.rumbo = self._girado(np.array([1.0, 0.0]), rng.uniform(0, math.tau))
        self.vel = np.zeros(2)
        self.susto = self.cansancio = self.resto = 0.0
        self.reloj = rng.uniform(0, 10)

    @staticmethod
    def _girado(v, a):
        c, s = math.cos(a), math.sin(a)
        return np.array([c * v[0] - s * v[1], s * v[0] + c * v[1]])

    def actualizar(self, dt, level, jugador, balas=()):
        """Devuelve cuántos krill atrapó el jugador en este fotograma."""
        if self.cantidad <= 0:
            return 0
        self.reloj += dt
        delta = self.pos - jugador
        d = max(float(np.linalg.norm(delta)), 1e-6)
        visto = se_ven(level, jugador, self.pos)
        huye = visto and d < 2.0
        self.susto = max(0.0, self.susto - dt * 0.7)
        if huye:
            self.susto = min(1.0, self.susto + dt * 4)
        if any(np.linalg.norm(self.pos - b.pos) < 0.7 for b in balas):
            self.susto = 1.0
        # se cansa al huir: insistiendo, lo alcanzas
        self.cansancio = min(1.0, max(0.0, self.cansancio + dt * (0.3 if huye else -0.15)))

        if huye:
            meta = delta / d
        else:
            meta = self._girado(self.rumbo, math.sin(self.reloj * 0.9) * 0.8)
        self.rumbo = self.rumbo + (meta - self.rumbo) * min(1.0, dt * 3)
        self.rumbo /= max(np.linalg.norm(self.rumbo), 1e-6)

        rapidez = PASEO + self.susto * (HUIDA - PASEO) * (1 - 0.7 * self.cansancio)
        antes = self.pos
        self.pos = move(level, self.pos, self.rumbo * rapidez * dt)
        self.vel = (self.pos - antes) / max(dt, 1e-6)
        if np.linalg.norm(self.pos - antes) < rapidez * dt * 0.5:     # pared: se escurre
            self.rumbo = self._girado(self.rumbo, self.rng.choice((-1, 1)) * self.rng.uniform(1.3, 2.4))

        if not (visto and d < AGARRE):
            return 0
        self.resto += POR_SEGUNDO * dt
        n = min(int(self.resto), self.cantidad)
        self.resto -= n
        self.cantidad -= n
        return n

    def datos(self):
        """Lo que necesita la GPU."""
        altura = 0.42 + 0.08 * math.sin(self.reloj * 1.3)
        return (*self.pos, altura, self.cantidad / self.total, *self.vel, self.susto)
