"""Bogavante: tenazas de cerca, embestida y un remolino que arrastra al jugador hacia él."""
import numpy as np

from enemigos import se_ven
from marioneta import Marioneta
from world import move

ARRASTRE = 1.9          # m/s. El jugador anda a 3: se puede escapar
DURA, ENFRIA = 2.0, 7.0
AVISOS = dict(tenazas=0.55, embestida=0.8, remolino=0.7)


class Conducta(Marioneta):
    def __init__(self, *a):
        super().__init__(*a)
        self.enfriado, self.propio = 0.0, 0.0

    def actualizar(self, dt, level, malla, jugador, golpear, disparar):
        antes = self.estado
        self.enfriado -= dt
        super().actualizar(dt, level, malla, jugador, golpear, disparar)
        if antes != "ataca" and self.estado == "ataca":
            d = np.linalg.norm(jugador - self.pos)
            self.ataque = ("tenazas" if d < 1.6 else
                           "remolino" if d > 2.5 and self.enfriado <= 0 else "embestida")
            self.aviso = self.reloj = AVISOS[self.ataque]
        if self.estado in ("remolino", "embiste"):
            self.propio += dt
            self.anim, self.tiempo = self.estado, self.propio
        else:
            self.propio = 0.0
        fuerza = 0.0
        if self.estado == "remolino":
            fuerza = 1.0
        elif self.estado == "ataca" and self.ataque == "remolino":
            fuerza = 0.6 * (1 - max(self.reloj, 0) / self.aviso)
        self.uniforme["remolino"] = fuerza

    def _pensar(self, dt, level, malla, jugador, golpear, disparar):
        delta = jugador - self.pos
        d = max(float(np.linalg.norm(delta)), 1e-6)
        if self.estado == "remolino":
            self.reloj -= dt
            self._girar(delta, self.t.giro * dt)
            visto = se_ven(level, self.pos, jugador)
            if visto and d < 1.3:                       # te atrapó: tenazas
                self.estado = "ataca"
            elif not visto or self.reloj <= 0:          # esconderse lo corta
                self.estado, self.reloj = "recupera", self.t.pausa
            else:                                       # mueve al jugador sin cruzar paredes
                jugador[:] = move(level, jugador, -delta / d * ARRASTRE * dt)
        elif self.estado == "ataca" and self.reloj <= dt and self.ataque == "remolino":
            self.estado, self.reloj, self.enfriado = "remolino", DURA, ENFRIA
        elif self.estado == "ataca" and self.reloj <= dt and self.ataque == "tenazas":
            if d < 1.5 and delta @ self.rumbo > 0.3 * d and se_ven(level, self.pos, jugador):
                golpear(self.dano)
            self.estado, self.reloj = "recupera", self.t.pausa
        else:
            super()._pensar(dt, level, malla, jugador, golpear, disparar)
