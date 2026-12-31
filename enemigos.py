"""Navegación y comportamiento. Lógica pura: solo usa level.a / level.b."""
import heapq
import math
import time

import numpy as np

from bestiario import CUADROS, FAUNA, RANGOS, TIPOS, UNICOS, VISTAS, nombres
from world import collide

CELDA = 0.25
ALTURA_OJO = 0.5        # la fija main.py: lo que sea más bajo no tapa
CLARO = 0.35                # distancia mínima del centro al eje de una pared


def cruz(u, v):
    return u[..., 0] * v[..., 1] - u[..., 1] * v[..., 0]


def toque_pared(level, p, q, macizo=False):
    """Fracción t (0..1) del primer cruce del segmento pq con una pared, o None."""
    r, s, w = q - p, level.b - level.a, level.a - p
    den = cruz(r, s)
    ok = np.abs(den) > 1e-12
    den = np.where(ok, den, 1.0)
    t, k = cruz(w, s) / den, cruz(w, r) / den
    m = ok & (t >= 0) & (t <= 1) & (k >= 0) & (k <= 1)
    m &= np.array([n != "vacio" for n in getattr(level, "material", [None] * len(level.a))])
    if not macizo and getattr(level, "alto", None):     # vista y balas pasan sobre lo bajo
        m &= np.array(level.alto) >= ALTURA_OJO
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

    def _vecindario(self):
        """Lista de vecinas por índice plano; se calcula una sola vez por sala."""
        self.ady = [()] * (self.w * self.h)
        for x, y in np.argwhere(self.libre).tolist():
            self.ady[x * self.h + y] = [(i * self.h + j, d) for (i, j), d in self.vecinas((x, y))]

    def actualizar(self, jugador):
        """Dijkstra desde el jugador; solo cuando cambia de celda."""
        meta = self.celda(jugador)
        ahora = time.perf_counter()
        if meta == self.meta or ahora - getattr(self, "ultimo", 0) < 0.25:
            return
        self.ultimo, self.meta = ahora, meta
        if not hasattr(self, "ady"):
            self._vecindario()
        inicio = meta[0] * self.h + meta[1]
        if not self.ady[inicio]:            # jugador pegado a una pared
            self.ady[inicio] = [(i * self.h + j, d) for (i, j), d in self.vecinas(meta)]
        dist = [math.inf] * len(self.ady)
        dist[inicio] = 0.0
        cola = [(0.0, inicio)]
        ady, sacar, meter = self.ady, heapq.heappop, heapq.heappush
        while cola:
            d, c = sacar(cola)
            if d > dist[c]:
                continue
            for n, paso in ady[c]:
                nueva = d + paso
                if nueva < dist[n]:
                    dist[n] = nueva
                    meter(cola, (nueva, n))
        self.dist = np.array(dist).reshape(self.w, self.h)

    def siguiente(self, p, alejarse=False):
        """Centro de la celda vecina que acerca (o aleja) del jugador."""
        c = self.celda(p)
        opciones = [n for n, _ in self.vecinas(c) if np.isfinite(self.dist[n])]
        if not opciones:
            return None
        n = (max if alejarse else min)(opciones, key=lambda n: self.dist[n])
        return (np.array(n) + 0.5) * CELDA


class Enemigo:
    def __init__(self, tipo, pos, rango=0):
        self.tipo, self.t, self.rango = tipo, TIPOS[tipo], rango
        vida, self.fuerza, self.rapidez = RANGOS[rango]
        self.pos = np.array(pos, float)
        self.vida = self.vida_max = int(self.t.vida * vida)
        self.estado, self.reloj, self.sprite = "dormido", 0.0, None
        a = (self.pos[0] * 7.3 + self.pos[1] * 3.1) % math.tau
        self.rumbo = np.array([math.cos(a), math.sin(a)])      # hacia dónde mira
        self.tiempo, self.anim, self.antes, self.recorrido = 0.0, "quieto", "dormido", 0.0
        self.eventos, self.cuerpo, self.luz = [], None, None

    @property
    def vivo(self):
        return self.estado != "muerto"

    @property
    def dano(self):
        return int(self.t.dano * self.fuerza)

    def crear_sprites(self):
        base = dict(pos=self.pos.copy(), width=self.t.alto, height=self.t.alto, z=0.0, glow=0.0)
        self.cuerpo = dict(base, name=f"{self.tipo}{self.rango}_f_quieto0")
        if self.t.cuerpo.get("brilla"):
            self.luz = dict(base, name=f"{self.tipo}{self.rango}_luz_0", glow=1.0)
        return [s for s in (self.cuerpo, self.luz) if s]

    def pintar(self, observador, marcado=False):
        """Elige cuadro, vista y reflejo según dónde mira y desde dónde lo ven."""
        v = self.pos - observador
        v = v / max(np.linalg.norm(v), 1e-6)
        cara = -float(self.rumbo @ v)                        # 1 = te mira de frente
        vista = "f" if cara > 0.6 else "e" if cara < -0.6 else "l"
        estado = self.anim
        if estado not in VISTAS[vista]:
            if estado == "quieto" and vista != "f":
                estado = "camina"
            else:
                vista = "f"
        n, fps = CUADROS[estado]
        if self.anim == "ataca":
            i = 2 if self.estado == "embiste" else min(1, int((1 - self.reloj / self.t.aviso) * 2))
        elif self.anim == "muerto":
            i = min(n - 1, int(self.tiempo * fps))
        else:
            i = 0 if estado != self.anim else int(self.tiempo * fps) % n
        derecha = float(self.rumbo[1] * v[0] - self.rumbo[0] * v[1])      # ¿mira a tu derecha?
        ancho = -self.t.alto if vista == "l" and derecha < 0 else self.t.alto
        self.cuerpo.update(name=f"{self.tipo}{self.rango}_{vista}_{estado}{i}", pos=self.pos.copy(),
                           width=ancho, glow=2.0 if marcado and self.vivo else 0.0)
        if self.luz:
            visible = vista == "f" and self.vivo and self.anim != "oculto"
            self.luz.update(name=f"{self.tipo}{self.rango}_luz_{int(self.tiempo * 6) % 4}",
                            pos=self.pos.copy(), height=self.t.alto if visible else 0.0)

    def actualizar(self, dt, level, malla, jugador, golpear, disparar):
        """Piensa, gira, anima y anota qué sonidos hizo."""
        donde = self.pos.copy()
        self._pensar(dt, level, malla, jugador, golpear, disparar)
        movido = float(np.linalg.norm(self.pos - donde))
        if self.vivo and self.estado in ("persigue", "recupera"):
            meta = self._mirar(donde, movido, jugador)
            self._girar(meta, self.t.giro * dt)
        anim = ("ataca" if self.estado in ("ataca", "embiste") else
                self.estado if self.estado in ("dolor", "muerto") else
                "oculto" if self.estado == "dormido" and self.t.emboscada else
                "camina" if movido > 1e-4 else "quieto")
        self.tiempo = 0.0 if anim != self.anim else self.tiempo + dt
        self.anim = anim
        if self.estado != self.antes:
            evento = {"ataca": "ataca", "dolor": "dolor", "muerto": "muerte"}.get(self.estado)
            if self.antes == "dormido" and self.vivo:
                evento = "alerta"
            if evento:
                self.eventos.append(f"{self.tipo}_{evento}")
            self.antes = self.estado
        self.recorrido += movido
        if self.recorrido > 0.6:
            self.recorrido = 0.0
            self.eventos.append(f"{self.tipo}_paso")

    def _girar(self, meta, maximo):
        if np.linalg.norm(meta) < 1e-6:
            return
        a = math.atan2(self.rumbo[1], self.rumbo[0])
        d = (math.atan2(meta[1], meta[0]) - a + math.pi) % math.tau - math.pi
        a += max(-maximo, min(maximo, d))
        self.rumbo = np.array([math.cos(a), math.sin(a)])

    # ---------- puntos que cada enemigo puede redefinir ----------
    def imagenes(self):
        return set(nombres(self.tipo, self.rango))

    def _mirar(self, donde, movido, jugador):
        return self.pos - donde if movido > 1e-4 and not self.t.huye else jugador - self.pos

    def _destino(self, malla, jugador, huir):
        return malla.siguiente(self.pos, huir)

    def por_la_pinza(self, origen, direccion):
        u = direccion / np.linalg.norm(direccion)
        pinza = np.array([-self.rumbo[1], self.rumbo[0]])
        desvio = origen + u * ((self.pos - origen) @ u) - self.pos
        return desvio @ pinza > 0.05 or -u @ pinza > 0.7

    def blindar(self, origen, direccion, d):
        return max(1, int(d * self.t.blindaje)) if self.por_la_pinza(origen, direccion) else d

    def herir(self, dano):
        if not self.vivo:
            return
        self.vida -= dano
        if self.vida <= 0:
            self.estado = "muerto"
        elif not self.t.firme:
            self.estado, self.reloj = "dolor", 0.2      # interrumpe su ataque
        elif self.estado == "dormido":
            self.estado = "persigue"

    def _embestir(self, dt, level, jugador, golpear):
        paso = self.rumbo * self.t.embiste * self.rapidez * dt
        if toque_pared(level, self.pos, self.pos + paso + self.rumbo * 0.4, True) is not None:
            self.estado, self.reloj = "dolor", 1.5      # chocó: aturdido, a castigar
            return
        self.pos = collide(level, self.pos + paso)
        if np.linalg.norm(jugador - self.pos) < 0.8:
            golpear(self.dano)
            self.estado, self.reloj = "recupera", self.t.pausa
        elif self.reloj <= 0:
            self.estado, self.reloj = "recupera", self.t.pausa

    def _pensar(self, dt, level, malla, jugador, golpear, disparar):
        if not self.vivo:
            return
        delta = jugador - self.pos
        dist = float(np.linalg.norm(delta))
        visto = se_ven(level, self.pos, jugador)
        self.reloj -= dt
        if self.estado == "dormido":
            if visto and dist < (self.t.emboscada or 10):
                self.estado, self.reloj = "persigue", 0.3 if self.t.emboscada else 0.5
        elif self.estado == "dolor":
            if self.reloj <= 0:
                self.estado = "persigue"
        elif self.estado == "embiste":
            self._embestir(dt, level, jugador, golpear)
        elif self.estado == "ataca":                    # quieto mientras avisa
            if self.reloj <= 0:
                if self.t.embiste:                      # el rumbo se fijó al avisar
                    self.estado, self.reloj = "embiste", 1.2
                    return
                if self.t.proyectil:
                    disparar(self, delta / max(dist, 1e-6))
                elif visto and dist <= self.t.alcance + 0.3 and delta @ self.rumbo > 0.3 * dist:
                    golpear(self.dano)
                self.estado, self.reloj = "recupera", self.t.pausa
        else:                                           # persigue o recupera
            huir = visto and dist < self.t.huye
            if self.estado == "recupera" and self.reloj <= 0:
                self.estado = "persigue"
            if self.estado == "persigue" and self.reloj <= 0 and visto and dist <= self.t.alcance:
                self.estado, self.reloj = "ataca", self.t.aviso
                self.rumbo = delta / max(dist, 1e-6)
            elif huir or not visto or dist > (self.t.alcance * 0.7 if self.t.huye else 0.6):
                destino = self._destino(malla, jugador, huir)
                if destino is not None:
                    v = destino - self.pos
                    n = np.linalg.norm(v)
                    if n > 1e-6:
                        avance = min(self.t.vel * self.rapidez * dt, n)
                        self.pos = collide(level, self.pos + v / n * avance)
