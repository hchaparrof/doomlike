"""Ermitaño: se disfraza de roca y vive de prestado. Si le rompes la casa, huye a buscar otra."""
import numpy as np

from armas import al_segmento
from enemigos import toque_pared
from marioneta import Marioneta
from world import move

CASAS = ("caracola", "barril", "escafandra")
ATAQUE = dict(caracola=("pinzazo", 0.45), barril=("rodar", 0.7), escafandra=("cabezazo", 0.8))
PROPIOS = ("rueda", "trile", "desnudo", "busca")


class Conducta(Marioneta):
    def __init__(self, *a):
        super().__init__(*a)
        self.casas = CASAS[:self.rango + 1]                 # rango alto, más casas
        self.casa = self.rng.choice(self.casas)
        self.aguante_max = 60.0 * self.vida_max / self.t.vida
        self.aguante, self.mudas = self.aguante_max, 1      # solo encuentra otra casa una vez
        self.propio = self.estreno = self.enfriado = 0.0
        self.anim = "oculto"
        self.conchas, self.malla = [], None        # casas vacías en el suelo

    def actualizar(self, dt, *a):
        antes, self.malla = self.estado, a[1]
        self.enfriado -= dt
        self.estreno = max(0.0, self.estreno - dt)
        super().actualizar(dt, *a)
        if antes != "ataca" and self.estado == "ataca":
            if self.casa is None:
                self.ataque, self.aviso = "pinzazo", 0.45
            else:
                self.ataque, self.aviso = ATAQUE[self.casa]
            self.reloj = self.aviso
        if self.estado in PROPIOS:
            self.propio += dt
            self.anim, self.tiempo = self.estado, self.propio
        else:
            self.propio = 0.0
        self.uniforme["escafandra"] = (1.0 if self.estado == "ataca" else 0.5) if self.vivo else 0.0
        self.uniforme["brillos"] = min(1.0, self.estreno)

    def _sitio(self):
        """Un punto libre a 1.5-3.5 m, a la vista y lejos de las otras casas."""
        for _ in range(40):
            a, r = self.rng.uniform(0, 6.283), self.rng.uniform(1.5, 3.5)
            p = self.pos + r * np.array([np.cos(a), np.sin(a)])
            if (p.min() > 0 and self.malla.libre[self.malla.celda(p)]
                    and toque_pared(self.malla_nivel, self.pos, p) is None
                    and all(np.linalg.norm(p - q) > 1.2 for q in self.conchas)):
                return p

    def _trile(self):
        """Se esconde y pasa a otra casa; deja la anterior donde estaba."""
        if not self.conchas:                        # reparte: con la suya son tres
            for _ in range(2):
                p = self._sitio()
                if p is not None:
                    self.conchas.append(p)
        if self.conchas:
            i = self.rng.randrange(len(self.conchas))
            self.pos, self.conchas[i] = self.conchas[i], self.pos.copy()
            self.enfriado = 6.0
            self._ir("trile", 1.5)

    def rayo(self, desde, hasta, pared):
        """Cada disparo pasa por aquí: una casa vacía alcanzada se rompe."""
        for i, p in enumerate(self.conchas):
            d, t = al_segmento(p, desde, hasta)
            if d < 0.35 and (pared is None or t < pared):
                del self.conchas[i]
                return

    def _ir(self, estado, reloj):
        self.estado, self.reloj, self.propio = estado, reloj, 0.0

    def _pensar(self, dt, level, malla, jugador, golpear, disparar):
        self.malla_nivel = level
        delta = jugador - self.pos
        d = float(np.linalg.norm(delta))
        if self.estado == "ataca" and self.ataque == "rodar" and self.reloj <= dt:
            self.rumbo = delta / max(d, 1e-6)
            self._ir("rueda", 1.1)
        elif self.estado == "rueda":
            self.reloj -= dt
            paso = self.rumbo * 6 * self.rapidez * dt
            if toque_pared(level, self.pos, self.pos + paso + self.rumbo * 0.4, True) is not None:
                self._ir("dolor", 1.4)                      # se estrella: a castigar
                return
            self.pos = move(level, self.pos, paso)
            if np.linalg.norm(jugador - self.pos) < 0.8:
                golpear(self.dano)
                self._ir("recupera", self.t.pausa)
            elif self.reloj <= 0:
                self._ir("recupera", self.t.pausa)
        elif self.estado == "trile":
            self.reloj -= dt
            if self.reloj <= 0:
                self.estreno = 0.8
                self._ir("persigue", 0.0)
        elif self.estado == "persigue" and self.conchas and self.enfriado <= 0 and self.casa:
            self._trile()
        elif self.estado == "desnudo":
            self.reloj -= dt
            cerca = min(self.conchas, key=lambda p: np.linalg.norm(p - self.pos), default=None)
            if cerca is not None and np.linalg.norm(cerca - self.pos) < 0.4:    # recupera una vacía
                self.conchas = [p for p in self.conchas if p is not cerca]
                self.casa, self.aguante = self.vieja, self.aguante_max / 2
                self._ir("persigue", 0.4)
                return
            destino = cerca if cerca is not None else malla.siguiente(self.pos, True)
            if destino is not None:
                v = destino - self.pos
                n = max(float(np.linalg.norm(v)), 1e-6)
                self.rumbo = v / n
                self.pos = move(level, self.pos, v / n * min(n, 2.8 * dt))
            if self.reloj <= 0:
                self._ir("busca", 1.0)
        elif self.estado == "busca":
            self.reloj -= dt
            if self.reloj <= 0:
                otras = [c for c in CASAS if c != self.vieja]
                self.casa = self.rng.choice(otras)
                self.aguante, self.estreno = self.aguante_max, 1.2
                self._ir("persigue", 0.6)
        else:
            super()._pensar(dt, level, malla, jugador, golpear, disparar)

    def blindar(self, origen, direccion, d):
        if self.casa is None:
            return d
        frente = direccion @ self.rumbo < -0.3 * np.linalg.norm(direccion)
        if self.estado in ("trile", "rueda"):
            entra = 0.15
        elif self.casa == "escafandra":
            entra = 1.0 if frente else 0.1          # solo la mirilla delantera
        else:
            entra = 1.0 if frente else 0.3          # la concha cubre espalda y lados
        return max(1, int(d * entra))

    def herir(self, d):
        if not self.vivo:
            return
        if self.estado in ("desnudo", "busca", "rueda", "trile"):    # no se interrumpe
            self.vida -= d * (2 if self.casa is None else 1)
            if self.vida <= 0:
                self.estado = "muerto"
        else:
            super().herir(d)
        if not self.vivo or self.casa is None:
            return
        self.aguante -= max(d, 5)
        if self.aguante <= 0:                        # casa rota: huye desnudo
            self.vieja, self.casa = self.casa, None
            if self.mudas:
                self.mudas -= 1
                self._ir("desnudo", 3.5)
        elif self.enfriado <= 0 and self.estado == "dolor" and self.malla is not None:
            self._trile()

    def pintar(self, observador, marcado=False):
        self.rotas = {c for c in CASAS if c != self.casa}
        oculto = self.anim == "oculto"
        if not oculto:
            self.rotas.add("disfraz")
        if oculto or (self.anim in ("rueda", "trile")):
            self.rotas.add("cuerpo")
        if self.casa is not None:
            self.rotas.add("blando")
        super().pintar(observador, marcado)
        casa = self.casa or getattr(self, "vieja", "caracola")
        real = self.sprites[casa]
        for i in (0, 1):                            # las casas vacías se ven igual que la suya
            copia, p = self.sprites[f"copia{i + 1}"], self.partes[casa]
            hay = self.vivo and i < len(self.conchas)
            copia.update(name=self._nombre(p), width=p["tam"][0], height=p["tam"][1] if hay else 0.0,
                         z=p["pos"][2] - p["tam"][1] / 2 - 0.1, material=1)
            if hay:
                copia["pos"] = self.conchas[i]
        if self.estado == "trile" and self.reloj < 0.45:    # la pista: la ocupada tiembla
            real["giro"] += 0.22 * np.sin(self.propio * 40)
