"""Isópodo gigante: duerme hecho bola, al despertar levanta nieve marina y rueda dentro de ella."""
import numpy as np

from enemigos import toque_pared
from marioneta import Marioneta
from world import move

VISIBLE = 2.2       # m: rodando entre la nieve solo se le ve a esta distancia


class Conducta(Marioneta):
    def __init__(self, *a):
        super().__init__(*a)
        self.anim = "oculto"
        self.propio = self.nevada = self.muestra = 0.0
        self.copos, self.surco = [], []             # posiciones en el mundo

    def actualizar(self, dt, level, malla, jugador, golpear, disparar):
        antes = self.estado
        super().actualizar(dt, level, malla, jugador, golpear, disparar)
        if antes == "dormido" and self.vivo and self.estado != "dormido":
            self.estado, self.reloj = "nevada", 1.2
            self.copos = [self.pos + self.rng.uniform(.6, 2.6) * np.array([np.cos(a), np.sin(a)])
                          for a in np.linspace(0, 6.283, 6, endpoint=False)]
        elif antes != "ataca" and self.estado == "ataca":
            cerca = np.linalg.norm(jugador - self.pos) < 1.5
            self.ataque, self.aviso = ("mordisco", 0.5) if cerca else ("rodar", 0.7)
            self.reloj = self.aviso
        if self.estado in ("nevada", "rueda"):
            self.propio += dt
            self.anim, self.tiempo = self.estado, self.propio
        else:
            self.propio = 0.0
        meta = 1.0 if self.vivo and self.estado != "dormido" else 0.0
        self.nevada += max(-dt / 2, min(dt, meta - self.nevada))
        self.surco = [(p, t - dt) for p, t in self.surco if t > dt]

    def _pensar(self, dt, level, malla, jugador, golpear, disparar):
        delta = jugador - self.pos
        d = max(float(np.linalg.norm(delta)), 1e-6)
        if self.estado == "nevada":
            self.reloj -= dt
            if self.reloj <= 0:
                self.estado = "persigue"
        elif self.estado == "ataca" and self.ataque == "rodar" and self.reloj <= dt:
            self.rumbo = delta / d
            self.estado, self.reloj, self.propio = "rueda", 1.6, 0.0
        elif self.estado == "rueda":
            self.reloj -= dt
            self._girar(delta, 0.9 * dt)                # curva un poco hacia ti
            paso = self.rumbo * 4.5 * self.rapidez * dt
            if toque_pared(level, self.pos, self.pos + paso + self.rumbo * 0.4, True) is not None:
                self.estado, self.reloj = "dolor", 1.6  # se estrella y se desenrolla
                return
            self.pos = move(level, self.pos, paso)
            self.muestra -= dt
            if self.muestra <= 0:
                self.muestra = 0.18
                self.surco = self.surco[-4:] + [(self.pos.copy(), 1.4)]
            if np.linalg.norm(jugador - self.pos) < 0.8:
                golpear(self.dano)
                self.estado, self.reloj = "recupera", self.t.pausa
            elif self.reloj <= 0:
                self.estado, self.reloj = "recupera", self.t.pausa
        else:
            super()._pensar(dt, level, malla, jugador, golpear, disparar)

    def hecho_bola(self):
        return self.estado in ("dormido", "nevada", "rueda")

    def blindar(self, origen, direccion, d):
        return max(1, int(d * 0.2)) if self.hecho_bola() else d

    def herir(self, dano):
        if self.vivo and self.estado == "dolor":        # aturdido: no se reinicia el aturdimiento
            self.vida -= dano
            if self.vida <= 0:
                self.estado = "muerto"
        else:
            super().herir(dano)

    def pintar(self, observador, marcado=False):
        bola = self.anim in ("oculto", "nevada", "rueda")
        lejos = self.anim == "rueda" and np.linalg.norm(self.pos - observador) > VISIBLE
        self.rotas = {"abierto"} if bola else {"bola"}
        if lejos and not marcado:
            self.rotas.add("bola")
        self.uniforme["nevada"] = self.nevada
        for i in range(5):
            self.uniforme[f"surco{i}"] = min(1.0, self.surco[i][1]) if i < len(self.surco) else 0.0
        super().pintar(observador, marcado)
        for i, p in enumerate(self.copos):
            self.sprites[f"nieve{i}"]["pos"] = p
        for i in range(5):
            s = self.sprites[f"surco{i}"]
            if i < len(self.surco):
                s["pos"] = self.surco[i][0]
            else:
                s["height"] = 0.0
        if self.nevada <= 0:
            for i in range(6):
                self.sprites[f"nieve{i}"]["height"] = 0.0
