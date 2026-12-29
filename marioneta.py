"""Enemigos articulados: cada uno vive en enemigo/<nombre>/. Aquí solo está lo común."""
import fnmatch
import importlib
import json
import math
import random
import re
from pathlib import Path

import numpy as np
import pygame

from bestiario import COLORES
from enemigos import Enemigo

RAIZ = Path(__file__).parent / "enemigo"


def leer(tipo, nombre):
    return json.loads((RAIZ / tipo / nombre).read_text(encoding="utf-8"))


def es_marioneta(tipo):
    return (RAIZ / tipo / "cuerpo.json").exists()


def crear(tipo, pos, rango=0):
    """Fábrica: la conducta propia si existe; si no, el enemigo de siempre."""
    if not es_marioneta(tipo):
        return Enemigo(tipo, pos, rango)
    propia = (RAIZ / tipo / "conducta.py").exists()
    clase = importlib.import_module(f"enemigo.{tipo}.conducta").Conducta if propia else Marioneta
    return clase(tipo, pos, rango)


def lista_efectos():
    """{nombre: código WGSL}. Cada 'fn fx_nombre' de enemigo/*/efectos.wgsl es un efecto."""
    res = {}
    for f in sorted(RAIZ.glob("*/efectos.wgsl")):
        codigo = f.read_text(encoding="utf-8")
        for nombre in re.findall(r"fn fx_(\w+)", codigo):
            res[nombre] = codigo
    return dict(sorted(res.items()))


def compilar_efectos():
    """Escribe los efectos de todos los enemigos dentro de sprites.wgsl."""
    efectos = lista_efectos()
    casos = "".join(f"        case {i}u: {{ return fx_{n}(uv, valor, base); }}\n"
                    for i, n in enumerate(efectos, 1))
    bloque = ("\n".join(dict.fromkeys(efectos.values()))
              + "\nfn aplicar_fx(id: u32, uv: vec2f, valor: f32, base: vec4f) -> vec4f {\n"
              + "    switch id {\n" + casos + "        default: { return vec4f(0.0); }\n    }\n}\n")
    archivo = Path(__file__).parent / "sprites.wgsl"
    viejo = archivo.read_text(encoding="utf-8")
    nuevo = re.sub(r"(// <efectos>\n).*?(// </efectos>)", lambda m: m[1] + bloque + m[2], viejo, flags=re.S)
    if nuevo != viejo:
        archivo.write_text(nuevo, encoding="utf-8")


compilar_efectos()
IDS = {n: i for i, n in enumerate(lista_efectos(), 1)}


def normales(surf):
    """Mapa de normales automático: abomba la silueta y marca el relieve del dibujo."""
    rgb = pygame.surfarray.array3d(surf).astype(float)
    dentro = pygame.surfarray.array_alpha(surf) > 100
    capa, alto = dentro.copy(), np.zeros(dentro.shape)
    for _ in range(9):
        alto += capa
        p = np.pad(capa, 1)
        capa = capa & p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]
    alto = np.sqrt(alto) * 2.2 + rgb.mean(axis=2) / 255 * 1.5 * dentro
    dx, dy = np.gradient(alto)                      # ejes (x, y hacia abajo)
    n = np.dstack([-dx, dy, np.ones_like(alto)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    out = surf.copy()
    pygame.surfarray.blit_array(out, ((n * 0.5 + 0.5) * 255).astype(np.uint8))
    pygame.surfarray.pixels_alpha(out)[:] = pygame.surfarray.array_alpha(surf)
    return out


def imagen(nombre):
    """'cangrejo:palma@1' (color) o 'cangrejo:palma@1#n' (normales)."""
    tipo, resto = nombre.split(":")
    parte, rango = resto.removesuffix("#n").split("@")
    archivo = RAIZ / tipo / "partes" / f"{parte}.png"
    if not archivo.exists():
        archivo = archivo.with_suffix(".svg")
    surf = pygame.Surface((64, 64), pygame.SRCALPHA)
    surf.blit(pygame.transform.scale(pygame.image.load(str(archivo)), (64, 64)), (0, 0))
    if nombre.endswith("#n"):
        return normales(surf)
    if not parte.startswith("_"):       # las imágenes "_nombre" conservan sus colores
        surf.fill((*COLORES[int(rango)], 255), special_flags=pygame.BLEND_RGBA_MULT)
    return surf


class Marioneta(Enemigo):
    def __init__(self, tipo, pos, rango=0):
        super().__init__(tipo, pos, rango)
        self.partes = {k: p for k, p in leer(tipo, "cuerpo.json").items()
                       if rango in p.get("rangos", (0, 1, 2))}       # partes propias de cada rango
        self.clips = leer(tipo, "animaciones.json")
        self.rng = random.Random(f"{tipo}-{pos[0]:.2f}-{pos[1]:.2f}")
        self.rotas, self.ataque, self.aviso = set(), None, self.t.aviso
        self.sprites = {}
        self.uniforme = {}      # parte o grupo -> valor 0..1 que recibe su efecto

    def _nombre(self, parte):
        return f"{self.tipo}:{parte['img']}@{self.rango}"

    def imagenes(self):
        return {self._nombre(p) + s for p in self.partes.values() for s in ("", "#n")}

    def crear_sprites(self):
        self.sprites = {k: dict(name=self._nombre(p), pos=self.pos.copy(), width=0.0, height=0.0, z=0.0,
                                glow=0.0, giro=0.0, material=p.get("material", 0))
                        for k, p in self.partes.items()}
        return list(self.sprites.values())

    def _clip(self):
        nombre = self.ataque if self.anim == "ataca" else self.anim
        return nombre if nombre in self.clips else "quieto"

    def _pose(self, clip, nombre, fase):
        c = self.clips[clip]
        if self.anim == "ataca":
            t = 1 - max(self.reloj, 0) / self.aviso
        elif c["bucle"]:
            t = (self.tiempo / c["dur"] + fase) % 1
        else:
            t = min(self.tiempo / c["dur"], 1)
        pose = dict(dx=0.0, dy=0.0, dz=0.0, giro=0.0, alto=1.0)
        for patron, pista in c["pistas"].items():
            if fnmatch.fnmatch(nombre, patron):
                for k, v in pista.items():
                    x = float(np.interp(t, np.linspace(0, 1, len(v)), v))
                    pose[k] = pose[k] * x if k == "alto" else pose[k] + x
        return pose

    def pintar(self, observador, marcado=False):
        v = self.pos - observador
        v = v / max(np.linalg.norm(v), 1e-6)
        derecha = np.array([-v[1], v[0]])                       # derecha de la pantalla
        frente = self.rumbo
        lateral = np.array([-frente[1], frente[0]])             # lado de la pinza grande
        clip, puestas = self._clip(), {}
        for nombre, p in self.partes.items():              # el padre va antes que el hijo
            pose = self._pose(clip, nombre, p.get("fase", 0))
            w, h = p["tam"]
            giro = math.radians(pose["giro"] + p.get("giro", 0))
            if "padre" in p:
                pos0, z0, g0, espejo = puestas[p["padre"]]
                u, q = p["en"][0] * espejo, p["en"][1]
                c, s = math.cos(g0), math.sin(g0)
                pos = pos0 + derecha * (c * u - s * q) - v * 0.01
                z = z0 + s * u + c * q + pose["dz"]
                total = g0 + giro * espejo
            else:
                x, y, z = p["pos"]
                pos = self.pos + lateral * (x + pose["dx"]) + frente * (y + pose["dy"])
                z = (z + pose["dz"]) * pose["alto"]
                lado = p.get("lado", 0)
                cara = float(lateral @ derecha) * lado
                espejo = -1 if cara < 0 else 1
                if "fondo" in p:                               # ancho según desde dónde se mira
                    w = math.hypot(w * (lateral @ derecha), p["fondo"] * (frente @ derecha))
                elif lado:
                    w *= max(abs(cara), 0.45)
                total = giro * espejo
            puestas[nombre] = pos, z, total, espejo
            rota = p.get("grupo") in self.rotas
            valor = self.uniforme.get(nombre, self.uniforme.get(p.get("grupo"), 0.0))
            avisa = self.anim == "ataca" and self.ataque in p.get("avisa", ())
            self.sprites[nombre].update(
                efecto=IDS.get(p.get("efecto"), 0) if valor > 0 else 0, valor=min(valor, 1.0),
                pos=pos, width=w * espejo, height=0.0 if rota else h, z=z - h / 2, giro=total,
                glow=2.0 if marcado and self.vivo else 0.35 if avisa else 0.0)
