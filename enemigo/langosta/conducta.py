"""Langosta: grita con las antenas, dispara descargas y escapa con un coletazo."""
import numpy as np

from enemigos import se_ven
from marioneta import Marioneta
from world import move


class Conducta(Marioneta):
    def __init__(self, *a):
        super().__init__(*a)
        self.grito, self.en_salto = 0.0, 0.0

    def actualizar(self, dt, level, malla, jugador, golpear, disparar):
        antes = self.estado
        super().actualizar(dt, level, malla, jugador, golpear, disparar)
        if antes == "dormido" and self.estado != "dormido" and self.vivo:
            self.grito = 1.2
        self.grito = max(0.0, self.grito - dt)
        if antes != "ataca" and self.estado == "ataca":
            cerca = np.linalg.norm(jugador - self.pos) < 1.5
            self.ataque, self.aviso = ("coletazo", 0.35) if cerca else ("descarga", 0.9)
            self.reloj = self.aviso
        if self.estado == "salto":
            self.en_salto += dt
            self.anim, self.tiempo = "salto", self.en_salto
        carga = 0.0
        if self.estado == "ataca" and self.ataque == "descarga":
            carga = min(1.0, 1 - max(self.reloj, 0) / self.aviso)
        grito = min(1.0, self.grito)
        self.uniforme["antenas"] = max(0.3, carga, grito) if self.vivo else 0.0
        self.uniforme["chispas"] = max(carga ** 2, grito) if self.vivo else 0.0

    def _pensar(self, dt, level, malla, jugador, golpear, disparar):
        if self.estado == "salto":
            self.reloj -= dt
            self.pos = move(level, self.pos, -self.rumbo * 6 * self.rapidez * dt)
            if self.reloj <= 0:
                self.estado, self.reloj = "recupera", self.t.pausa
        elif self.estado == "ataca" and self.ataque == "coletazo" and self.reloj <= dt:
            if np.linalg.norm(jugador - self.pos) < 1.6 and se_ven(level, self.pos, jugador):
                golpear(self.dano // 2)
            self.estado, self.reloj, self.en_salto = "salto", 0.35, 0.0
        else:
            super()._pensar(dt, level, malla, jugador, golpear, disparar)
