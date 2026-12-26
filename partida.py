"""Une la red (red.py) con las salas generadas (llenar.py) y el juego (main.py)."""
import math
import random
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
import pygame

import main
from llenar import NS, llenar
from red import OPUESTA, crear_piso
from svg_map import load_level

AQUI = Path(__file__).parent
# Cada piso: cuántas salas tiene y a qué pisos bajan sus escaleras (máx. 3).
# Ruta alternativa: añade "3b": dict(salas=6, sigue=[4]) y pon sigue=[3, "3b"] en el piso 2.
RECETAS = {1: dict(salas=7, sigue=[2]), 2: dict(salas=9, sigue=[3]),
           3: dict(salas=10, sigue=[4]), 4: dict(salas=12, sigue=[5]),
           5: dict(salas=14, sigue=[])}       # sin escaleras = piso del jefe
ENTRADA = 0.8       # metros desde el ancla hacia dentro al llegar (fuera del portal)
TAMANOS = dict(inicio=["chica"], tesoro=["chica"], llave=["mediana"], santuario=["mediana"],
               combate=["mediana", "grande"], salida=["mediana"], jefe=["grande"])
COLOR = dict(inicio=(200, 200, 200), combate=(190, 70, 60), tesoro=(230, 190, 40),
             llave=(80, 200, 230), santuario=(160, 90, 200), salida=(70, 180, 80),
             jefe=(255, 30, 30))


def nombre(piso, sala):
    return f"p{piso}_s{sala}.svg"


def anclas(root):
    return {e.get("data-lado"): np.array([float(e.get("cx")), float(e.get("cy"))])
            for e in root.iter(f"{{{NS}}}circle") if e.get("class") == "ancla"}


def llegada(puntos, lado, escala):
    """(posición, ángulo en grados) al entrar por la puerta de ese lado."""
    v = np.mean(list(puntos.values()), axis=0) - puntos[lado]
    v = v / np.linalg.norm(v)
    return puntos[lado] + v * ENTRADA * escala, math.degrees(math.atan2(v[1], v[0]))


def marca(root, clase, p, **datos):
    attr = {"class": clase, "cx": f"{p[0]:.1f}", "cy": f"{p[1]:.1f}", "r": "26"}
    attr.update({"data-" + k: str(v) for k, v in datos.items()})
    ET.SubElement(root, f"{{{NS}}}circle", attr)


def icono(root, nombre_, p, alto=0.3, z=0.62):
    marca(root, "sprite", p, sprite=nombre_, height=alto, width=alto, z=z, glow=1)


class Partida:
    """Progreso de una partida. Solo existe en memoria el piso actual."""

    def __init__(self, seed):
        self.seed = seed
        self.llaves, self.visitadas = set(), set()
        self.generar_piso(1)

    def generar_piso(self, id_):
        """Mismo seed e id = mismo piso, sin importar el orden en que se generen."""
        receta = RECETAS[id_]
        self.piso = crear_piso(id_, receta["salas"], self.seed, not receta["sigue"])
        self.sigue = receta["sigue"]
        self.niveles, self.llave_en, self.escaleras, self.meta = {}, {}, {}, None
        rng = random.Random(f"{self.seed}-cascarones-{id_}")
        arboles = {}
        for sala in self.piso.salas:
            tam = rng.choice(TAMANOS[sala.tipo])
            opciones = sorted((AQUI / "cascarones").glob(f"*_{tam}.svg"))
            if not opciones:
                raise SystemExit("Faltan cascarones: ejecuta python cascarones.py")
            arbol = llenar(rng.choice(opciones), f"{self.seed}-{id_}-{sala.id}")[0]
            arboles[sala.id] = arbol.getroot()
        for sala in self.piso.salas:
            self._armar(self.piso, sala, arboles)

    def _armar(self, piso, sala, arboles):
        root = arboles[sala.id]
        escala = float(root.get("data-scale", 64))
        propias = anclas(root)
        ruta = AQUI / "salas" / nombre(piso.numero, sala.id)    # solo existe en memoria

        for lado, destino in sala.puertas.items():
            otro = arboles[destino]
            pos, ang = llegada(anclas(otro), OPUESTA[lado], float(otro.get("data-scale", 64)))
            marca(root, "portal", propias[lado], target=nombre(piso.numero, destino),
                  x=f"{pos[0]:.1f}", y=f"{pos[1]:.1f}", angle=f"{ang:.1f}")
            icono(root, "puerta_" + piso.salas[destino].tipo, propias[lado])
            if destino == piso.salida:
                icono(root, "candado", propias[lado], z=0.28)

        libres = [l for l in "NSOE" if l not in sala.puertas]
        usada = next(iter(sala.puertas))
        frente = OPUESTA[usada] if OPUESTA[usada] in libres else (libres or [None])[0]
        if sala.tipo == "salida":       # el piso siguiente aún no existe
            self.escaleras[ruta] = []
            for lado, destino in zip(sorted(libres, key=lambda l: l != frente), self.sigue):
                self.escaleras[ruta].append((propias[lado] / escala, destino))
                icono(root, "escalera", propias[lado])
        elif sala.tipo == "jefe":                       # de momento, tocar la meta = ganar
            self.meta = ruta, propias[frente] / escala
            icono(root, "escalera", propias[frente])
        elif sala.tipo == "llave":
            p = propias[frente] if frente else next(
                np.array([float(e.get("cx")), float(e.get("cy"))])
                for e in root.iter(f"{{{NS}}}circle") if e.get("data-kind") == "objeto")
            self.llave_en[ruta] = p / escala
            icono(root, "llave", p, alto=0.35, z=0.15)

        pos, ang = llegada(propias, usada, escala)      # punto de partida de la sala
        jugador = next(e for e in root.iter() if e.get("id") == "player")
        jugador.set("cx", f"{pos[0]:.1f}")
        jugador.set("cy", f"{pos[1]:.1f}")
        jugador.set("data-angle", f"{ang:.1f}")
        self.niveles[ruta] = load_level(root)

    def primera(self):
        return AQUI / "salas" / nombre(self.piso.numero, 0)

    def ubicar(self, ruta):
        return self.piso, int(re.search(r"_s(\d+)", ruta.name).group(1))


def aplicar_llave(partida, ruta, level):
    """Cierra o abre las puertas hacia la salida. Devuelve True si algo cambió."""
    piso, _ = partida.ubicar(ruta)
    abierta = piso.numero in partida.llaves
    cambio = False
    for portal in level.portals:
        if portal["target"] == nombre(piso.numero, piso.salida):
            portal.setdefault("radio", portal["radius"])
            radio = portal["radio"] if abierta else 0.0
            cambio |= radio != portal["radius"]
            portal["radius"] = radio
    for s in level.sprites:
        if s["name"] == "candado" and abierta:
            s["height"] = 0.0           # el shader no dibuja sprites de alto 0
    return cambio


def dibujar_piso(screen, partida, ruta):
    piso, actual = partida.ubicar(ruta)
    vistas = {i for p, i in partida.visitadas if p == piso.numero}
    conocidas = vistas | {j for i in vistas for j in piso.salas[i].puertas.values()}
    xs = [s.celda[0] for s in piso.salas]
    ys = [s.celda[1] for s in piso.salas]
    paso = min(32, 210 // (max(max(xs) - min(xs), max(ys) - min(ys)) + 1))
    screen.fill((0, 0, 0, 180))

    def centro(i):
        x, y = piso.salas[i].celda
        return ((x - min(xs)) * paso + 10 + paso // 2, (y - min(ys)) * paso + 10 + paso // 2)

    for i in vistas:
        for j in piso.salas[i].puertas.values():
            pygame.draw.line(screen, (150, 150, 150), centro(i), centro(j), 3)
    for i in conocidas:
        r = pygame.Rect(0, 0, paso - 8, paso - 8)
        r.center = centro(i)
        color = COLOR[piso.salas[i].tipo]
        pygame.draw.rect(screen, color, r, 0 if i in vistas else 2)
        if i == actual:
            pygame.draw.rect(screen, (255, 255, 0), r.inflate(6, 6), 2)


class Juego(main.Game):
    def __init__(self, canvas, partida):
        super().__init__(canvas, next((AQUI / "cascarones").glob("*.svg")))
        self.partida, self.ver_piso, self.sala, self.ganado = partida, False, None, False
        self._cargar_piso()
        dibujar_sala = main.draw_minimap        # reemplaza el minimapa sin tocar main.py

        def minimapa(screen, level, pos, angle):
            if self.ver_piso:
                dibujar_piso(screen, self.partida, self.world.path)
            else:
                dibujar_sala(screen, level, pos, angle)
        main.draw_minimap = minimapa

    def on_key(self, event):
        if event["key"].lower() == "tab":
            if event["event_type"] == "key_down" and "tab" not in self.keys:
                self.ver_piso = not self.ver_piso
                self.keys.add("tab")
                return
        super().on_key(event)

    def _cargar_piso(self):
        # No se puede volver a subir: se descarta el piso anterior y sus recursos de GPU
        self.world.cache = {r: (n, []) for r, n in self.partida.niveles.items()}
        self.renderer.cache.clear()
        self.renderer.sprite_buffers.clear()
        self.world.load(self.partida.primera())
        self.pos, self.angle = self.world.level.start.copy(), self.world.level.angle
        self._entrar()

    def _entrar(self):
        self.sala = self.world.path
        piso, i = self.partida.ubicar(self.sala)
        self.partida.visitadas.add((piso.numero, i))
        if aplicar_llave(self.partida, self.sala, self.world.level):
            self.renderer.cache.pop(id(self.world.level), None)
        print(f"Piso {piso.numero} - sala {i} ({piso.salas[i].tipo})")

    def update(self, dt):
        super().update(dt)
        if self.world.path != self.sala:
            self._entrar()
        piso, _ = self.partida.ubicar(self.sala)
        llave = self.partida.llave_en.get(self.sala)
        if (llave is not None and piso.numero not in self.partida.llaves
                and np.linalg.norm(self.pos - llave) < 0.5):
            self.partida.llaves.add(piso.numero)
            for s in self.world.level.sprites:
                if s["name"] == "llave":
                    s["height"] = 0.0
            self.audio.play("clic")
            print("Llave del piso", piso.numero)
        if self.partida.meta and not self.ganado:
            ruta, meta = self.partida.meta
            if self.sala == ruta and np.linalg.norm(self.pos - meta) < 0.5:
                self.ganado = True
                print("¡Partida completada!")
        for punto, destino in self.partida.escaleras.get(self.sala, []):
            if np.linalg.norm(self.pos - punto) < 0.5:
                self.partida.generar_piso(destino)
                self._cargar_piso()
                self.world.events.append(("teleport", None))
                break
