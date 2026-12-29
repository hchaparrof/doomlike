"""Cangrejo: camina de lado, tiene dos ataques y su pinza grande se puede romper."""
import numpy as np

from marioneta import Marioneta


class Conducta(Marioneta):
    def __init__(self, *a):
        super().__init__(*a)
        self.pinza = 60.0 * self.vida_max / self.t.vida     # aguante de la pinza grande
        self.sentido_paso = 1 if self.pos.sum() % 2 < 1 else -1
        self.enfriado, self.en_guardia = 0.0, 0.0

    @property
    def dano(self):
        base = super().dano
        return base if self.ataque == "mazazo" else base // 2

    def actualizar(self, dt, *a):
        antes = self.estado
        self.enfriado -= dt
        super().actualizar(dt, *a)
        if self.estado == "guardia":
            self.en_guardia += dt
            self._girar(a[2] - self.pos, self.t.giro * dt)      # a[2] = jugador
            self.anim, self.tiempo = "guardia", self.en_guardia
            self.uniforme["pinza_grande"] = max(0.01, min(1, self.en_guardia * 4, self.reloj * 4))
        else:
            self.uniforme["pinza_grande"] = 0.0
        if antes != "ataca" and self.estado == "ataca":
            fuerte = self.pinza > 0 and self.rng.random() < 0.45
            self.ataque = "mazazo" if fuerte else "pellizco"
            self.aviso = 0.95 if fuerte else 0.4
            self.reloj = self.aviso
        elif antes == "recupera" and self.estado == "persigue":
            self.sentido_paso = self.rng.choice((-1, 1))

    def _pensar(self, dt, *a):
        if self.estado != "guardia":
            return super()._pensar(dt, *a)
        self.reloj -= dt
        if self.reloj <= 0:
            self.estado = "persigue"

    def herir(self, d):
        super().herir(d)
        if self.vivo and self.pinza > 0 and self.enfriado <= 0 and self.estado in ("persigue", "recupera"):
            self.estado, self.reloj = "guardia", 1.6
            self.en_guardia, self.enfriado = 0.0, 4.0

    def blindar(self, origen, direccion, d):
        de_frente = direccion @ self.rumbo < -0.3 * np.linalg.norm(direccion)
        cubre = self.por_la_pinza(origen, direccion) or (self.estado == "guardia" and de_frente)
        if self.pinza <= 0 or not cubre:
            return d
        entra = max(1, int(d * self.t.blindaje))
        self.pinza -= d - entra
        if self.pinza <= 0:                     # se rompe: aturdido y luego más rápido
            self.rotas.add("pinza_grande")
            self.rapidez *= 1.35
            self.estado, self.reloj = "dolor", 0.9
        return entra

    def _destino(self, malla, jugador, huir):
        v = jugador - self.pos
        d = np.linalg.norm(v)
        if 1.3 < d < 3.5 and self.estado == "recupera":     # rodea de lado sin darte la espalda
            return self.pos + np.array([-v[1], v[0]]) / d * 0.6 * self.sentido_paso
        return super()._destino(malla, jugador, huir)

    def _mirar(self, donde, movido, jugador):
        return jugador - self.pos
