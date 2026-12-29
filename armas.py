"""Armas, proyectiles y el estado de combate de una sala. Lógica pura."""
import math
import random
from dataclasses import dataclass

import numpy as np

from enemigos import Malla, se_ven, toque_pared


@dataclass(frozen=True)
class Arma:
    clase: str              # "melee" | "hitscan" | "proyectil"
    dano: int
    cadencia: float         # segundos entre ataques
    municion: str = None
    alcance: float = 20.0
    perdigones: int = 1
    dispersion: float = 0.0     # radianes
    velocidad: float = 0.0
    radio: float = 0.0          # explosión
    ruido: float = 14.0         # metros de recorrido a los que despierta


ARMAS = {
    "cuchillo": Arma("melee", 30, 0.45, alcance=1.1, ruido=2),
    "pistola":  Arma("hitscan", 20, 0.35, "balas", dispersion=0.015),
    "escopeta": Arma("hitscan", 9, 0.9, "cartuchos", perdigones=8, dispersion=0.13),
    "lanzador": Arma("proyectil", 70, 1.1, "cargas", velocidad=9, radio=1.6),
}


class Jugador:
    """Lo que persiste entre salas y pisos."""

    def __init__(self):
        self.vida = 100
        self.municion = dict(balas=40, cartuchos=12, cargas=4)
        self.arma, self.espera, self.golpeado, self.retroceso = "pistola", 0.0, 0.0, 0.0

    def danar(self, d):
        self.vida = max(0, self.vida - d)
        self.golpeado = 0.3

    def cambiar(self, nombre=None):
        orden = list(ARMAS)
        self.arma = nombre or orden[(orden.index(self.arma) + 1) % len(orden)]


@dataclass(eq=False)
class Bala:
    pos: np.ndarray
    vel: np.ndarray
    dano: int
    del_jugador: bool
    radio: float = 0.0
    vida: float = 4.0


def al_segmento(p, a, b):
    """(distancia, t) del punto p al segmento ab."""
    e = b - a
    t = float(np.clip((p - a) @ e / max(e @ e, 1e-12), 0, 1))
    return float(np.linalg.norm(p - a - t * e)), t


class Combate:
    """Enemigos y proyectiles de una sala."""

    def __init__(self, level, enemigos, jugador, seed=0):
        self.level, self.enemigos, self.jugador = level, enemigos, jugador
        self.malla = Malla(level)
        self.balas, self.efectos, self.eventos, self.esquirlas = [], [], [], []     # efectos: [pos, tiempo]
        self.rng = random.Random(seed)
        self.gracia = 1.0           # segundos sin que actúen al entrar

    def _lado(self, e, origen, direccion, d):
        """La pinza grande cubre su lado derecho: depende de hacia dónde mira."""
        u = direccion / np.linalg.norm(direccion)
        pinza = np.array([-e.rumbo[1], e.rumbo[0]])
        desvio = origen + u * ((e.pos - origen) @ u) - e.pos    # por dónde pasa el disparo
        if desvio @ pinza > 0.05 or -u @ pinza > 0.7:
            return max(1, int(d * e.t.blindaje))
        return d

    def _dano(self, e, d):
        vivo = e.vivo
        e.herir(d)
        if vivo:
            for _ in range(min(3, e.t.cuerpo["percebes"])):     # saltan percebes
                a = self.rng.uniform(0, math.tau)
                self.esquirlas.append([e.pos.copy(), np.array([math.cos(a), math.sin(a)]) * 1.5, 0.4, 1.0, 0.5])
            if not e.vivo:          # provisional: cada baja repone algo
                self.jugador.municion["balas"] += 8
                self.jugador.municion["cartuchos"] += 2
                self.jugador.municion["cargas"] += self.rng.random() < 0.25

    def _ruido(self, pos, alcance):
        """El sonido rodea las paredes: usa la distancia de recorrido."""
        self.malla.actualizar(pos)
        for e in self.enemigos:
            if e.estado == "dormido" and not e.t.emboscada and self.malla.dist[self.malla.celda(e.pos)] < alcance:
                e.estado = "persigue"

    def atacar(self, pos, angulo):
        j, a = self.jugador, ARMAS[self.jugador.arma]
        if j.espera > 0 or j.vida <= 0:
            return False
        if a.municion:
            if j.municion[a.municion] <= 0:
                return False
            j.municion[a.municion] -= 1
        j.espera, j.retroceso = a.cadencia, 0.15
        self.eventos.append(("golpe" if a.clase == "melee" else "disparo", None))
        frente = np.array([math.cos(angulo), math.sin(angulo)])
        vivos = [e for e in self.enemigos if e.vivo]
        if a.clase == "melee":
            for e in vivos:
                v = e.pos - pos
                d = np.linalg.norm(v)
                if d - e.t.radio < a.alcance and v @ frente > d * 0.6 and se_ven(self.level, pos, e.pos):
                    self._dano(e, a.dano)
        elif a.clase == "hitscan":
            for _ in range(a.perdigones):
                g = angulo + self.rng.uniform(-a.dispersion, a.dispersion)
                fin = pos + a.alcance * np.array([math.cos(g), math.sin(g)])
                pared = toque_pared(self.level, pos, fin)
                mejor, blanco = 1.0 if pared is None else pared, None
                for e in vivos:
                    d, t = al_segmento(e.pos, pos, fin)
                    if e.vivo and d < e.t.radio and t < mejor:
                        mejor, blanco = t, e
                if blanco:
                    self._dano(blanco, self._lado(blanco, pos, fin - pos, a.dano))
                self.efectos.append([pos + (fin - pos) * max(mejor - 0.005, 0), 0.1])
        else:
            self.balas.append(Bala(pos.copy(), frente * a.velocidad, a.dano, True, a.radio))
        self._ruido(pos, a.ruido)
        return True

    def _disparo_enemigo(self, e, direccion):
        angulos = (-0.25, 0, 0.25) if e.tipo == "jefe" else (0,)
        for g in angulos:
            c, s = math.cos(g), math.sin(g)
            v = np.array([c * direccion[0] - s * direccion[1], s * direccion[0] + c * direccion[1]])
            self.balas.append(Bala(e.pos.copy(), v * e.t.proyectil, e.dano, False))
        self.eventos.append(("disparo", e.pos.copy()))

    def _mover_balas(self, dt, pos):
        for b in list(self.balas):
            fin = b.pos + b.vel * dt
            pared = toque_pared(self.level, b.pos, fin)
            corte, golpeado = 1.0 if pared is None else pared, None
            blancos = ([(e, e.pos, e.t.radio) for e in self.enemigos if e.vivo]
                       if b.del_jugador else [(self.jugador, pos, 0.3)])
            for quien, p, radio in blancos:
                d, t = al_segmento(p, b.pos, fin)
                if d < radio and t <= corte:
                    corte, golpeado = t, quien
            b.vida -= dt
            if golpeado is None and pared is None and b.vida > 0:
                b.pos = fin
                continue
            impacto = b.pos + (fin - b.pos) * max(corte - 0.02, 0)
            if b.radio:                                 # explosión: también te alcanza
                for e in [e for e in self.enemigos if e.vivo]:
                    d = np.linalg.norm(e.pos - impacto)
                    if e is golpeado or (d < b.radio and se_ven(self.level, impacto, e.pos)):
                        self._dano(e, b.dano if e is golpeado else int(b.dano * (1 - d / b.radio)))
                d = np.linalg.norm(pos - impacto)
                if d < b.radio and se_ven(self.level, impacto, pos):
                    self.jugador.danar(int(b.dano * 0.4 * (1 - d / b.radio)))
                self.efectos.append([impacto, 0.25])
                self.eventos.append(("disparo", impacto))
            elif golpeado is not None:
                golpeado.danar(b.dano)
            else:
                self.efectos.append([impacto, 0.1])
            self.balas.remove(b)

    def actualizar(self, dt, pos):
        j = self.jugador
        j.espera, j.golpeado, j.retroceso = (max(0, v - dt) for v in (j.espera, j.golpeado, j.retroceso))
        self.efectos = [[p, t - dt] for p, t in self.efectos if t > dt]
        self.gracia -= dt
        self.malla.actualizar(pos)
        if self.gracia <= 0:
            for e in self.enemigos:
                dormia = e.estado == "dormido"
                e.actualizar(dt, self.level, self.malla, pos, j.danar, self._disparo_enemigo)
                if dormia and e.t.alarma and e.estado != "dormido":
                    for otro in self.enemigos:
                        if otro.estado == "dormido" and not otro.t.emboscada:
                            otro.estado = "persigue"
        self._mover_balas(dt, pos)
        for q in self.esquirlas:                       # [pos, vel, z, vz, vida]
            q[0], q[2], q[3], q[4] = q[0] + q[1] * dt, max(0, q[2] + q[3] * dt), q[3] - 5 * dt, q[4] - dt
        self.esquirlas = [q for q in self.esquirlas if q[4] > 0]
        for e in self.enemigos:
            self.eventos += [(n, e.pos.copy()) for n in e.eventos]
            e.eventos.clear()
        vivos = [e for e in self.enemigos if e.vivo]
        for i, e in enumerate(vivos):                   # que no se amontonen
            for o in vivos[i + 1:]:
                v = e.pos - o.pos
                d = np.linalg.norm(v)
                if 1e-6 < d < 0.5:
                    empuje = v / d * (0.5 - d) / 2
                    if se_ven(self.level, e.pos, e.pos + empuje):
                        e.pos = e.pos + empuje
                    if se_ven(self.level, o.pos, o.pos - empuje):
                        o.pos = o.pos - empuje
