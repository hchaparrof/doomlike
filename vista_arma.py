"""Arma en primera persona: piezas, poses, estados y partículas de pantalla. Sin GPU.

Cada arma vive en arma/<nombre>/. Coordenadas: lienzo de 256×256 por pieza; la pantalla de
referencia mide 600 de alto y está centrada en x = 480.
"""
import importlib
import json
import math
import random
import re
from pathlib import Path

import numpy as np
import pygame

RAIZ = Path(__file__).parent / "arma"
LIENZO = 256          # unidades de las piezas
TEX = 512             # resolución de su textura
TIPOS_P = dict(burbuja=0, chispa=1, humo=2)


def T(x, y):
    return np.array([[1, 0, x], [0, 1, y], [0, 0, 1]], float)


def R(grados):
    c, s = math.cos(math.radians(grados)), math.sin(math.radians(grados))
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], float)


def archivo_de(nombre, parte):
    """'cuerpo' es del arma; '_manos/palma' es de una carpeta común."""
    carpeta, _, parte = parte.rpartition("/")
    base = RAIZ / (carpeta or nombre) / "partes" / parte
    png = base.with_suffix(".png")                        # un PNG propio manda
    return png if png.exists() else base.with_suffix(".svg")


def cargar(archivo):
    surf = pygame.Surface((TEX, TEX), pygame.SRCALPHA)
    surf.blit(pygame.transform.smoothscale(pygame.image.load(str(archivo)), (TEX, TEX)), (0, 0))
    return surf


def texturas(nombre, parte):
    """(color, relieve). Con x_n.svg/png se usan esas normales; si no, salen de la silueta."""
    archivo = archivo_de(nombre, parte)
    surf = cargar(archivo)
    color = np.frombuffer(pygame.image.tobytes(surf, "RGBA"), np.uint8).reshape(TEX, TEX, 4)
    mapa = relieve(surf)
    normales = archivo.with_name(archivo.stem + "_n" + archivo.suffix)
    if normales.exists():
        propio = np.frombuffer(pygame.image.tobytes(cargar(normales), "RGBA"),
                               np.uint8).reshape(TEX, TEX, 4)
        mapa[..., :3] = np.where(propio[..., 3:] > 100, propio[..., :3], mapa[..., :3])
    return color, mapa


def relieve(surf):
    """RGBA [filas, columnas]: normal en RGB y altura (para el paralaje) en A."""
    rgb = pygame.surfarray.array3d(surf).astype(float).transpose(1, 0, 2)
    dentro = pygame.surfarray.array_alpha(surf).T > 100
    capa, dist = dentro.copy(), np.zeros(dentro.shape)
    for _ in range(32):                                   # distancia al borde: abomba
        dist += capa
        p = np.pad(capa, 1)
        capa = capa & p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]
    alto = np.sqrt(dist) * 3.4 + rgb.mean(axis=2) / 255 * 2.2 * dentro
    for _ in range(2):                                    # suaviza escalones
        p = np.pad(alto, 1, mode="edge")
        alto = (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:] + 4 * alto) / 8
    dy, dx = np.gradient(alto)
    n = np.dstack([-dx, dy, np.ones_like(alto)])          # y hacia arriba
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    a = np.clip(alto / max(alto.max(), 1e-6), 0, 1)
    return (np.dstack([n * 0.5 + 0.5, a]) * 255).astype(np.uint8)


class Conducta:
    """Base. Cada arma puede redefinir actualizar() en arma/<nombre>/conducta.py."""

    def actualizar(self, arma, dt, municion):
        pass


class Modelo:
    def __init__(self, nombre):
        self.nombre = nombre
        leer = lambda f: json.loads((RAIZ / nombre / f).read_text(encoding="utf-8"))
        self.cuerpo, self.clips = leer("cuerpo.json"), leer("animaciones.json")
        ajuste = RAIZ / nombre / "ajuste.json"                 # colocación guardada desde el visor
        if ajuste.exists():
            self.cuerpo.update(leer("ajuste.json"))
        self.partes = self.cuerpo["partes"]                      # de atrás hacia delante
        self.visibles = [p for p in self.partes if "img" in p]
        self.por_nombre = {p["nombre"]: p for p in self.partes}
        pares = [texturas(nombre, p["img"]) for p in self.visibles]
        self.atlas = np.stack([c for c, _ in pares] + [n for _, n in pares])
        anclas = RAIZ / "_manos" / "anclas.json"
        self.ancla = json.loads(anclas.read_text()) if anclas.exists() else [128, 128]
        ruta = RAIZ / nombre / "efectos.wgsl"
        self.wgsl = ruta.read_text(encoding="utf-8") if ruta.exists() else ""
        self.efectos = {n: i for i, n in enumerate(re.findall(r"fn fx_(\w+)", self.wgsl), 1)}
        if (RAIZ / nombre / "conducta.py").exists():
            mod = importlib.import_module(f"arma.{nombre}.conducta")
            self.conducta = importlib.reload(mod).Conducta()
        else:
            self.conducta = Conducta()


class VistaArma:
    def __init__(self, seed=0):
        self.rng = random.Random(seed)
        self.version = 0
        self.estilo = "2d"          # "2d" usa arma/<nombre>_2d si existe
        self.recargar()
        self.nombre, self.clip, self.t = None, "sacar", 0.0
        self.pedida = None
        self.uniforme, self.ajuste = {}, {}
        self.particulas = []        # [x, y, vx, vy, vida, total, radio, tipo]
        self.mundo = []             # (tipo, cantidad) para renderer.particulas
        self.sonidos = []
        self.fase, self.lag = 0.0, np.zeros(2)
        self.tiempo, self.destello = 0.0, 0.0

    def recargar(self):
        """Vuelve a leer todas las carpetas. Si una falla, conserva la anterior."""
        viejos = getattr(self, "modelos", {})
        self.modelos = {}
        for carpeta in sorted(RAIZ.glob("*/cuerpo.json")):
            n = carpeta.parent.name
            try:
                self.modelos[n] = Modelo(n)
            except Exception as error:
                print(f"Arma '{n}':", error)
                if n in viejos:
                    self.modelos[n] = viejos[n]
        self.version += 1

    def _buscar(self, nombre):
        propio = self.modelos.get(f"{nombre}_2d") if self.estilo == "2d" else None
        return propio or self.modelos.get(nombre)

    def tiene(self, nombre):
        return nombre in self.modelos

    @property
    def modelo(self):
        return self._buscar(self.nombre)

    def alternar_estilo(self):
        self.estilo = "2d" if self.estilo == "3d" else "3d"
        self.uniforme.clear()
        self.particulas.clear()
        if self.modelo:
            self._poner("sacar")
        print("Estilo de arma:", self.estilo.upper())

    def animar_carga(self):
        """Solo visual: el juego todavía no tiene recarga."""
        if self.modelo and "recargar" in self.modelo.clips:
            self._poner("recargar")

    def duracion(self, nombre, clip):
        m = self._buscar(nombre)
        return m.clips.get(clip, {}).get("dur", 0.0) if m else 0.0

    def _poner(self, clip):
        self.clip, self.t = clip, 0.0
        self._eventos(-1.0, 0.0)

    def disparar(self):
        if self.modelo:
            self._poner("disparo")

    def vacio(self):
        if self.modelo and self.clip == "reposo":
            self._poner("vacio")

    # ---------- cada fotograma ----------
    def actualizar(self, dt, arma, municion=None, avance=0.0, giro=0.0):
        """arma: la que tiene el jugador. avance: metros andados. giro: radianes girados."""
        self.tiempo += dt
        self.destello = max(0.0, self.destello - dt * 9)
        if self.nombre is None:
            self.nombre = arma
            self._poner("sacar")
        elif arma != self.nombre and arma != self.pedida:
            self.pedida = arma
            if self.modelo:
                self._poner("guardar")
        antes, self.t = self.t, self.t + dt
        self._eventos(antes, self.t)
        if self.pedida and (not self.modelo or self.t >= self.duracion(self.nombre, "guardar")):
            self.nombre, self.pedida = self.pedida, None
            self.uniforme.clear()
            self.particulas.clear()
            self._poner("sacar")
        elif self.clip not in ("reposo", "guardar") and self.t >= self.duracion(self.nombre, self.clip):
            self._poner("reposo")
        self.fase += avance * 3.4
        objetivo = np.array([np.clip(-giro / max(dt, 1e-4) * 14, -45, 45), 0.0])
        self.lag += (objetivo - self.lag) * min(1.0, dt * 9)
        self.ajuste = {}
        if self.modelo:
            self.modelo.conducta.actualizar(self, dt, municion)
        self._mover_particulas(dt)

    def _eventos(self, desde, hasta):
        m = self.modelo
        if not m:
            return
        for t, tipo, *resto in m.clips.get(self.clip, {}).get("eventos", []):
            if not desde < t <= hasta:
                continue
            if tipo == "destello":
                self.destello = 1.0
            elif tipo.startswith("sonido:"):
                self.sonidos.append(tipo[7:])
            elif tipo.startswith("mundo:"):
                self.mundo.append((tipo[6:], resto[0]))
            else:
                self.emitir(tipo, resto[0], resto[1])

    def emitir(self, tipo, punto, cantidad):
        x, y = self.punto(punto)
        for _ in range(cantidad):
            a, r = self.rng.uniform(0, math.tau), self.rng.random()
            vx, vy = math.cos(a) * r, math.sin(a) * r
            if tipo == "chispa":
                vx, vy, vida, radio = vx * 420 - 150, vy * 420 - 100, .12 + .2 * r, 7
            elif tipo == "burbuja":
                vx, vy, vida, radio = vx * 90 - 30, vy * 60 - 40, .5 + self.rng.random(), 4 + 9 * r
            else:
                vx, vy, vida, radio = vx * 30, vy * 20 - 25, .7 + r, 18
            self.particulas.append([x, y, vx, vy, vida, vida, radio, TIPOS_P[tipo]])

    def _mover_particulas(self, dt):
        for p in self.particulas:
            if p[7] == 0:                                  # la burbuja sube y oscila
                p[3] -= 160 * dt
                p[2] += math.sin(self.tiempo * 9 + p[6]) * 60 * dt
            p[2] *= math.exp(-2.5 * dt)
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[4] -= dt
        self.particulas = [p for p in self.particulas if p[4] > 0][-200:]

    # ---------- poses ----------
    def _pose(self, nombre):
        pose = dict(dx=0.0, dy=0.0, giro=0.0, escala=1.0, ancho=1.0, alto=1.0, sesgo=0.0, alfa=None)
        clip = self.modelo.clips.get(self.clip, {})
        k = min(self.t / max(clip.get("dur", 1), 1e-6), 1.0)
        for canal, v in clip.get("pistas", {}).get(nombre, {}).items():
            pose[canal] = float(np.interp(k, np.linspace(0, 1, len(v)), v))
        for canal, v in self.ajuste.get(nombre, {}).items():
            pose[canal] = pose[canal] + v if pose[canal] is not None else v
        return pose

    # ---------- tubos: cargadores, cartuchos... ----------
    def _tubo(self, nombre):
        """[ax, ay, ra, bx, by, rb, cara, rodar]: extremos con su radio (cerca = grande),
        qué tapa se ve (-1 la de a, 1 la de b) y cuánto ha rodado sobre su eje."""
        clip = self.modelo.clips.get(self.clip, {})
        claves = clip.get("tubos", {}).get(nombre)
        if not claves:
            return self.modelo.cuerpo["tubos"][nombre]
        k = min(self.t / clip["dur"], 1.0)
        t = [c[0] for c in claves]
        return [float(np.interp(k, t, [c[i] for c in claves])) for i in range(1, 9)]

    def _local_tubo(self, parte):
        """Coloca una pieza dibujada en vertical (60 de ancho, 120 de largo) según su papel."""
        ax, ay, ra, bx, by, rb, cara, rodar = self._tubo(parte["tubo"])
        papel = parte["papel"]
        if papel == "brazo":            # la manga va del extremo b a un punto fuera de pantalla
            ax, ay, ra = bx, by, rb * 0.9
            bx, by = parte["hasta"]
            rb = rb * 1.7
            papel = "cuerpo"
            if ay >= 300:
                ax, ay, ra, bx, by, rb = 0, 900, 1, 0, 960, 1      # guardada: fuera de vista
        largo = max(math.hypot(bx - ax, by - ay), 1e-3)
        angulo = math.degrees(math.atan2(by - ay, bx - ax)) - 90
        medio, radio = ((ax + bx) / 2, (ay + by) / 2), (ra + rb) / 2
        alfa, cono, lado, sx, sy = None, 0.0, 0.0, radio / 30, largo / 120
        if papel == "cuerpo":
            cono = (rb - ra) / (ra + rb)
        elif papel == "pegado":                      # ventana, etiqueta: dan la vuelta al tubo
            giro = rodar + parte.get("fase", 0.0)
            lado, sx = math.sin(giro) * radio * 0.7, sx * max(math.cos(giro), 0.0)
            alfa = 1.0 if math.cos(giro) > 0.08 else 0.0
        elif papel in ("fondo_a", "cara_a", "fondo_b", "cara_b"):
            medio, r = ((ax, ay), ra) if papel.endswith("a") else ((bx, by), rb)
            sx, sy = r / 30, r / 30 * max(abs(cara), 0.25)
            if papel.startswith("cara"):
                alfa = 1.0 if cara * (-1 if papel == "cara_a" else 1) > 0.05 else 0.0
        elif papel == "mano":                        # sigue el extremo b y crece al acercarse
            medio, angulo, sx = (bx, by), cara * 30, rb / 20
            sy = sx
            alfa = 1.0 if by < 300 else 0.0
        m = (T(*medio) @ R(angulo) @ T(lado, 0) @ np.diag([max(sx, 1e-3), sy, 1.0]) @ T(-128, -128))
        pose = self._pose(parte["nombre"])
        if alfa is not None:
            pose["alfa"] = alfa
        pose["cono"] = cono
        return m, pose

    def _local(self, parte):
        if "tubo" in parte:
            return self._local_tubo(parte)
        p = self._pose(parte["nombre"])
        u, v = parte.get("eje", (128, 128))
        s = np.diag([p["escala"] * p["ancho"], p["escala"] * p["alto"], 1.0])
        k = np.array([[1, p["sesgo"], 0], [0, 1, 0], [0, 0, 1]], float)
        m = T(p["dx"] + u, p["dy"] + v) @ R(p["giro"]) @ k @ s @ T(-u, -v)
        if "en" in parte:                      # pieza común: se lleva a su sitio en esta arma
            ax, ay = self.modelo.ancla
            m = m @ T(parte["en"][0] - ax, parte["en"][1] - ay)
        return m, p

    def _cadena(self, parte):
        m, _ = self._local(parte)
        if "padre" in parte:
            m = self._cadena(self.modelo.por_nombre[parte["padre"]]) @ m
        return m

    def _colocar(self, prof):
        """Matriz lienzo -> pantalla, con respiración, paso y retraso al girar."""
        c = self.modelo.cuerpo
        x, y = c["origen"]
        ox = self.lag[0] + math.sin(self.fase) * 9
        oy = abs(math.cos(self.fase)) * 9 + math.sin(self.tiempo * 1.7) * 4
        k = 0.6 + prof                                    # cada capa se mueve distinto
        return T(x + ox * k, y + oy * k) @ np.diag([c["tam"] / LIENZO] * 2 + [1.0])

    def punto(self, nombre):
        parte, u, v = self.modelo.cuerpo["puntos"][nombre]
        p = self.modelo.por_nombre[parte]
        return (self._colocar(p.get("prof", 0.4)) @ self._cadena(p) @ (u, v, 1))[:2]

    def instancias(self):
        """(N, 16) float32: matriz 2×3, capa, efecto, valor, relieve, brillo, alfa, cono y relleno."""
        if not self.modelo:
            return np.zeros((0, 16), np.float32)
        filas = []
        for capa, p in enumerate(self.modelo.visibles):
            local, pose = self._local(p)
            alfa = pose["alfa"]
            alfa = p.get("alfa", 1.0) if alfa is None else alfa
            if "padre" in p:
                local = self._cadena(self.modelo.por_nombre[p["padre"]]) @ local
            m = self._colocar(p.get("prof", 0.4)) @ local
            valor = self.uniforme.get(p["nombre"], 1.0)
            filas.append([*m[0], *m[1], capa, self.modelo.efectos.get(p.get("efecto"), 0),
                          valor, p.get("relieve", 0.02), p.get("glow", 0.0), alfa,
                          pose.get("cono", 0.0), 0, 0, 0])
        return np.array(filas, np.float32)

    def datos_particulas(self):
        """(N, 4) float32: x, y, radio, tipo + alfa (parte decimal)."""
        return np.array([[p[0], p[1], p[6] * (1.0 + (p[7] == 2) * (1 - p[4] / p[5]) * 2),
                          p[7] + 0.99 * min(1.0, p[4] / p[5] * 2)] for p in self.particulas],
                        np.float32).reshape(-1, 4)
