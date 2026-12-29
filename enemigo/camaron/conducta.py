"""Camarón: el enemigo común. Cada rango conserva lo anterior y añade algo.
0 zigzag · 1 rodea en grupo, ataca por turnos, esquiva y entra en frenesí · 2 luces y muda."""
import math

import numpy as np

from marioneta import Marioneta
from world import move

TURNOS = 2          # cuántos del grupo pueden atacar a la vez (rango 1 en adelante)


class Conducta(Marioneta):
    def __init__(self, *a):
        super().__init__(*a)
        self.base = self.rapidez
        self.enfriado = self.en_salto = self.frenesi = self.muda = 0.0
        self.caidos, self.reloj_paso, self.muda_pos = 0, self.rng.random() * 6, None
        self.huida, self.banco = np.zeros(2), [self]

    def actualizar(self, dt, level, malla, jugador, golpear, disparar):
        # Los camarones de una sala comparten malla: ahí se apuntan para coordinarse
        self.banco = malla.__dict__.setdefault("banco", [])
        if self not in self.banco:
            self.banco.append(self)
        caidos = sum(not c.vivo for c in self.banco)
        if caidos > self.caidos and self.rango >= 1:
            self.frenesi = 3.0
        self.caidos = caidos
        self.frenesi, self.muda = max(0, self.frenesi - dt), max(0, self.muda - dt)
        self.enfriado -= dt
        self.reloj_paso += dt
        self.rapidez = self.base * (1.4 if self.frenesi else 1.0)

        antes = self.estado
        super().actualizar(dt, level, malla, jugador, golpear, disparar)
        if antes != "ataca" and self.estado == "ataca":
            otros = sum(c.estado == "ataca" for c in self.banco if c is not self)
            if self.rango >= 1 and otros >= TURNOS:          # espera su turno
                self.estado, self.reloj, self.antes = "persigue", 0.25, "persigue"
                self.eventos = [e for e in self.eventos if not e.endswith("_ataca")]
            else:
                self.ataque, self.aviso = "zarpazo", self.t.aviso * (0.75 if self.frenesi else 1)
                self.reloj = self.aviso
        if self.estado == "salto":
            self.en_salto += dt
            self.anim, self.tiempo = "salto", self.en_salto
        luz = 0.0
        if self.vivo:
            luz = 1.0 if self.frenesi or self.estado == "ataca" else 0.45
        self.uniforme["luces"] = luz if self.rango == 2 else 0.0
        self.uniforme["muda"] = min(1.0, self.muda) if self.rango == 2 else 0.0

    def herir(self, d):
        super().herir(d)
        if not self.vivo or self.rango < 1 or self.enfriado > 0:
            return
        lado = np.array([-self.rumbo[1], self.rumbo[0]]) * self.rng.choice((-1, 1))
        self.huida = lado - self.rumbo * 0.4
        self.estado, self.reloj, self.en_salto, self.enfriado = "salto", 0.25, 0.0, 3.0
        if self.rango == 2 and self.muda_pos is None:        # deja la muda donde estaba
            self.muda_pos, self.muda = self.pos.copy(), 2.5

    def _pensar(self, dt, level, malla, jugador, golpear, disparar):
        if self.estado != "salto":
            return super()._pensar(dt, level, malla, jugador, golpear, disparar)
        self.reloj -= dt
        self.pos = move(level, self.pos, self.huida * 5 * self.rapidez * dt)
        if self.reloj <= 0:
            self.estado, self.reloj = "persigue", 0.2

    def _destino(self, malla, jugador, huir):
        v = jugador - self.pos
        d = max(np.linalg.norm(v), 1e-6)
        if self.rango >= 1 and 1.0 < d < 5:                  # cada uno busca su lado
            vivos = [c for c in self.banco if c.vivo]
            if len(vivos) > 1 and self in vivos:
                a = math.tau * vivos.index(self) / len(vivos)
                meta = jugador + 0.8 * np.array([math.cos(a), math.sin(a)]) - self.pos
                return self.pos + meta / max(np.linalg.norm(meta), 1e-6) * 0.5
        destino = super()._destino(malla, jugador, huir)
        if destino is None or d < 1.2:
            return destino
        return destino + np.array([-v[1], v[0]]) / d * 0.22 * math.sin(self.reloj_paso * 5)

    def pintar(self, observador, marcado=False):
        super().pintar(observador, marcado)
        if "muda" in self.sprites and self.muda_pos is not None:
            self.sprites["muda"]["pos"] = self.muda_pos
