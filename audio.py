"""Audio: buses, mezclas, pool de canales y sonido posicional sobre pygame.mixer."""
import json
import math
import random
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pygame

from sonidos import CATALOGO, cargar

BUSES = ("musica", "ambiente", "juego", "interfaz")

# Factor de cada bus según la situación (lo que no aparece vale 1)
MEZCLAS = {
    "normal": {},
    "pausa": {"juego": 0.0, "ambiente": 0.3, "musica": 0.5},
    "combate": {"ambiente": 0.4},
    "transicion": {"juego": 0.0, "ambiente": 0.0},
}

# Canales del mixer reservados para cada grupo
GRUPOS = {
    "ambiente": range(0, 4),
    "musica": range(4, 6),
    "interfaz": range(6, 9),
    "juego": range(9, 32),
}

OCLUSION = 0.55         # volumen que queda por cada pared cruzada
OCLUSION_MIN = 0.2


@dataclass(eq=False)
class Voz:
    nombre: str
    canal: int
    prioridad: int
    ganancia: float
    pos: object = None          # None = sin posición
    bucle: str = None           # clave si se repite
    fundido: float = 1.0
    meta: float = 1.0
    velocidad: float = 0.0      # cambio de fundido por segundo
    oclusion: float = None
    inicio: float = 0.0
    nivel_sonoro: float = 0.0   # último volumen aplicado


def paredes_cruzadas(level, desde, hasta):
    """Cuántos segmentos de pared hay entre dos puntos."""
    r = hasta - desde
    largo = np.linalg.norm(r)
    if largo < 1e-6:
        return 0
    s = level.b - level.a
    w = level.a - desde
    den = r[0] * s[:, 1] - r[1] * s[:, 0]
    ok = np.abs(den) > 1e-9
    den = np.where(ok, den, 1.0)
    t = (w[:, 0] * s[:, 1] - w[:, 1] * s[:, 0]) / den
    k = (w[:, 0] * r[1] - w[:, 1] * r[0]) / den
    # Se ignora lo que esté pegado a la fuente (p. ej. la propia puerta)
    return int((ok & (t > 0) & (t < 1 - 0.15 / largo) & (k >= 0) & (k <= 1)).sum())


class Audio:
    def __init__(self, ajustes="audio.json"):
        self.ajustes = Path(__file__).parent / ajustes
        self.volumen = dict(master=0.8, musica=0.7, ambiente=0.8, juego=1.0, interfaz=0.8)
        self.cargar_ajustes()
        self.mezcla = "normal"
        self.factor = {bus: 1.0 for bus in BUSES}
        self.paso_mezcla = 0.0
        self.voces = {}                 # canal -> Voz
        self.ultimo = {}                # nombre -> instante de la última vez
        self.oyente, self.angulo, self.level = np.zeros(2), 0.0, None
        try:
            pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512,
                              allowedchanges=0)
            pygame.mixer.set_num_channels(32)
            self.sonidos = cargar()     # nombre -> [variantes]
            self.activo = True
        except pygame.error as error:
            print("Sin audio:", error)
            self.activo = False

    # ---------- API ----------
    def play(self, nombre, pos=None, ganancia=1.0):
        """Sonido de una sola vez."""
        if not self.activo:
            return None
        d = CATALOGO[nombre]
        ahora = time.perf_counter()
        if ahora - self.ultimo.get(nombre, -1e9) < d.espera:
            return None
        if pos is not None and np.linalg.norm(pos - self.oyente) >= d.alcance:
            return None
        voz = self._lanzar(nombre, pos, ganancia)
        if voz:
            self.ultimo[nombre] = ahora
        return voz

    def loop(self, clave, nombre, pos=None, fundido=0.0):
        """Sonido continuo identificado por una clave; llamarlo dos veces no duplica."""
        if not self.activo:
            return None
        for voz in self.voces.values():
            if voz.bucle == clave and voz.nombre == nombre and voz.meta > 0:
                return voz
        self.stop(clave, fundido)
        return self._lanzar(nombre, pos, 1.0, clave, fundido)

    def stop(self, clave, fundido=0.0):
        for voz in list(self.voces.values()):
            if voz.bucle == clave:
                self._apagar(voz, fundido)

    def stop_posicionales(self):
        """Al cambiar de nivel: calla todo lo que tenía un lugar en el mapa."""
        for voz in list(self.voces.values()):
            if voz.pos is not None:
                self._apagar(voz, 0.0)

    def ambient(self, nombre, fundido=1.5):
        """Cambia el ambiente con fundido cruzado."""
        self.loop("ambiente", nombre, fundido=fundido)

    def music(self, nombre, fundido=2.0):
        self.loop("musica", nombre, fundido=fundido)

    def mix(self, nombre, fundido=0.5):
        if nombre not in MEZCLAS:
            raise KeyError(nombre)
        self.mezcla = nombre
        self.paso_mezcla = 1.0 / max(fundido, 0.001)

    def set_volumen(self, bus, valor):
        self.volumen[bus] = round(min(max(valor, 0.0), 1.0), 2)

    def cargar_ajustes(self):
        try:
            datos = json.loads(self.ajustes.read_text(encoding="utf-8"))
            for bus in self.volumen:
                if bus in datos:
                    self.set_volumen(bus, float(datos[bus]))
        except FileNotFoundError:
            pass
        except (OSError, ValueError, TypeError) as error:
            print("No se pudo leer", self.ajustes.name, "-", error)

    def guardar_ajustes(self):
        self.ajustes.write_text(json.dumps(self.volumen, indent=2), encoding="utf-8")

    def activas(self):
        return len(self.voces)

    # ---------- cada fotograma ----------
    def update(self, dt, pos, angle, level):
        if not self.activo:
            return
        self.oyente, self.angulo, self.level = pos.copy(), angle, level
        for bus in BUSES:
            meta = MEZCLAS[self.mezcla].get(bus, 1.0)
            paso = self.paso_mezcla * dt
            self.factor[bus] += min(max(meta - self.factor[bus], -paso), paso)
        for canal, voz in list(self.voces.items()):
            if not pygame.mixer.Channel(canal).get_busy():
                del self.voces[canal]
                continue
            if voz.velocidad:
                paso = voz.velocidad * dt
                voz.fundido += min(max(voz.meta - voz.fundido, -paso), paso)
            if voz.meta == 0 and voz.fundido <= 0:
                self._apagar(voz, 0.0)
                continue
            self._aplicar(voz, dt)

    # ---------- interno ----------
    def _lanzar(self, nombre, pos, ganancia, bucle=None, fundido=0.0):
        d = CATALOGO[nombre]
        prioridad = d.prioridad + (100 if bucle else 0)
        canal = self._canal(nombre, d, prioridad)
        if canal is None:
            return None
        voz = Voz(nombre, canal, prioridad, ganancia,
                  None if pos is None else np.array(pos, float), bucle,
                  inicio=time.perf_counter())
        if fundido > 0:
            voz.fundido, voz.velocidad = 0.0, 1.0 / fundido
        self.voces[canal] = voz
        ch = pygame.mixer.Channel(canal)
        ch.play(random.choice(self.sonidos[nombre]), loops=-1 if bucle else 0)
        self._aplicar(voz, 0.0)         # después de play: play reinicia el volumen
        return voz

    def _canal(self, nombre, d, prioridad):
        for canal, voz in list(self.voces.items()):
            if not pygame.mixer.Channel(canal).get_busy():
                del self.voces[canal]
        iguales = [v for v in self.voces.values() if v.nombre == nombre and not v.bucle]
        if d.maximo and len(iguales) >= d.maximo:
            return min(iguales, key=lambda v: v.inicio).canal
        grupo = GRUPOS[d.bus]
        for canal in grupo:
            if canal not in self.voces:
                return canal
        # Lleno: se roba la voz menos importante, más baja y más vieja
        victima = min((self.voces[c] for c in grupo),
                      key=lambda v: (v.prioridad, v.nivel_sonoro, v.inicio))
        return victima.canal if victima.prioridad <= prioridad else None

    def _apagar(self, voz, fundido):
        if fundido > 0:
            voz.meta, voz.velocidad = 0.0, 1.0 / fundido
            voz.bucle = f"{voz.bucle}:saliendo"
        else:
            pygame.mixer.Channel(voz.canal).stop()
            self.voces.pop(voz.canal, None)

    def _aplicar(self, voz, dt):
        d = CATALOGO[voz.nombre]
        v = (self.volumen["master"] * self.volumen[d.bus] * self.factor[d.bus]
             * d.volumen * voz.ganancia * voz.fundido)
        izq = der = 1.0
        if voz.pos is not None and self.level is not None:
            delta = voz.pos - self.oyente
            dist = float(np.linalg.norm(delta))
            lejos = max(dist - 1.0, 0.0) / max(d.alcance - 1.0, 0.001)
            v *= max(1.0 - lejos, 0.0) ** 2
            if v > 0:
                n = paredes_cruzadas(self.level, self.oyente, voz.pos)
                meta = max(OCLUSION ** n, OCLUSION_MIN)
                if voz.oclusion is None:
                    voz.oclusion = meta
                voz.oclusion += (meta - voz.oclusion) * min(dt * 10, 1.0)
                v *= voz.oclusion
            if dist > 1e-6:
                derecha = np.array([-math.sin(self.angulo), math.cos(self.angulo)])
                # Muy cerca se centra; 0.85 evita dejar un oído en silencio
                pan = float(delta @ derecha) / dist * min(dist, 1.0) * 0.85
                a = (pan + 1) * math.pi / 4
                izq = min(math.sqrt(2) * math.cos(a), 1.0)
                der = min(math.sqrt(2) * math.sin(a), 1.0)
        voz.nivel_sonoro = v
        pygame.mixer.Channel(voz.canal).set_volume(v * izq, v * der)
