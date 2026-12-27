"""Game + partida: pisos, llaves, combate y HUD."""
import random

import numpy as np
import pygame

import main
import sonidos
from armas import Combate, Jugador
from enemigos import TIPOS, Enemigo
from hud import Hud, PaseHud
from partida import Partida, aplicar_llave, dibujar_piso

RANURAS = 40        # sprites reservados para balas y efectos
ESTADOS = ["quieto", "ataca", "dolor", "muerto"]
EXTRAS = ["bala_enemiga", "bala_jugador", "chispa"]
CON_ENEMIGOS = ("combate", "llave", "salida", "jefe")


def poblar(tipo_sala, puntos, piso, entrada, rng):
    if tipo_sala not in CON_ENEMIGOS or not puntos:
        return []
    lejos = [p for p in puntos if np.linalg.norm(p - entrada) > 2.5]
    if tipo_sala == "jefe":
        return [Enemigo("jefe", max(puntos, key=lambda p: np.linalg.norm(p - entrada)))]
    opciones = ["bruto", "tirador"] + (["escupidor"] if piso > 1 else [])
    return [Enemigo(rng.choice(opciones), p, 1 + 0.15 * (piso - 1)) for p in lejos]


def sprite(nombre, pos, alto=0.0, z=0.0, glow=0.0):
    return dict(name=nombre, pos=np.array(pos, float), width=alto, height=alto, z=z, glow=glow)


def registrar_sonidos(audio):
    if not audio.activo:
        return
    rng = np.random.default_rng(2)
    for nombre, dur, tono, ruido in (("disparo", .18, 90, 1.0), ("golpe", .12, 180, .5),
                                     ("dolor", .15, 320, .3), ("muerte", .5, 110, .4)):
        t = np.arange(int(sonidos.SR * dur)) / sonidos.SR
        x = (1 - ruido) * np.sin(2 * np.pi * tono * t) + ruido * rng.uniform(-1, 1, len(t))
        onda = (x * np.exp(-t * 4 / dur) * 20000).astype(np.int16)
        sonidos.CATALOGO[nombre] = sonidos.Sonido("juego", 0.5, 6, maximo=4)
        audio.sonidos[nombre] = [pygame.sndarray.make_sound(np.column_stack([onda, onda]))]


class Juego(main.Game):
    def __init__(self, canvas, partida):
        super().__init__(canvas, next((partida.carpeta / "cascarones").glob("*.svg")))
        registrar_sonidos(self.audio)
        self.hud = Hud()
        pase = PaseHud(self.renderer.device, self.renderer.fmt)
        dibujar_escena = self.renderer.draw
        def dibujar(target, *args):
            dibujar_escena(target, *args)
            pase.dibujar(target, self._hud())
        self.renderer.draw = dibujar

        dibujar_sala = main.draw_minimap

        def minimapa(screen, level, pos, angle):
            if self.ver_piso:
                dibujar_piso(screen, self.partida, self.world.path)
            else:
                dibujar_sala(screen, level, pos, angle)
        main.draw_minimap = minimapa
        self.ver_piso = False
        self._empezar(partida)
    sentido = 0.0
    def _empezar(self, partida):
        self.partida, self.jugador, self.ganado = partida, Jugador(), False
        self._cargar_piso()

    def _cargar_piso(self):
        # No se puede volver a subir: se descarta el piso anterior y sus recursos de GPU
        self.world.cache = {r: (n, []) for r, n in self.partida.niveles.items()}
        self.renderer.cache.clear()
        self.renderer.sprite_buffers.clear()
        self.salas = {}
        self.world.load(self.partida.primera())
        self.pos, self.angle = self.world.level.start.copy(), self.world.level.angle
        self._entrar()

    def _preparar(self, ruta, level):
        """Una vez por sala y ANTES de dibujarla: la GPU fija atlas y nº de sprites."""
        piso, i = self.partida.ubicar(ruta)
        rng = random.Random(f"{self.partida.seed}-{piso.numero}-{i}-enemigos")
        enemigos = poblar(piso.salas[i].tipo, self.partida.spawns.get(ruta, []),
                          piso.numero if isinstance(piso.numero, int) else 3, level.start, rng)
        nombres = [f"{t}_{e}" for t in TIPOS for e in ESTADOS] + EXTRAS
        level.sprites += [sprite(n, (0, 0)) for n in nombres]       # ocultos: cargan el atlas
        for e in enemigos:
            e.sprite = sprite(f"{e.tipo}_quieto", e.pos, e.t.alto)
            level.sprites.append(e.sprite)
        ranuras = [sprite("chispa", (0, 0)) for _ in range(RANURAS)]
        level.sprites += ranuras
        return Combate(level, enemigos, self.jugador, seed=i), ranuras

    def _entrar(self):
        self.sala = self.world.path
        piso, i = self.partida.ubicar(self.sala)
        self.partida.visitadas.add((piso.numero, i))
        if self.sala not in self.salas:
            self.salas[self.sala] = self._preparar(self.sala, self.world.level)
        self.combate, self.ranuras = self.salas[self.sala]
        self.combate.gracia = 1.0
        self.combate.balas.clear()
        self.combate.efectos.clear()
        if aplicar_llave(self.partida, self.sala, self.world.level):
            self.renderer.cache.pop(id(self.world.level), None)

    def on_key(self, event):
        key = event["key"].lower()
        if event["event_type"] == "key_down" and key not in self.keys:
            if key == "tab":
                self.ver_piso = not self.ver_piso
            elif key == "q":
                self.jugador.cambiar()
            elif key in ("3", "4", "5", "6"):
                self.jugador.cambiar(["cuchillo", "pistola", "escopeta", "lanzador"][int(key) - 3])
            elif key == "enter" and (self.jugador.vida <= 0 or self.ganado):
                self._empezar(Partida(random.randrange(10**6)))
            elif key == "f":
                self.sentido = 4.0
        super().on_key(event)

    def update(self, dt):
        self.sentido = max(0.0, self.sentido - dt)
        if self.jugador.vida <= 0 or self.ganado:
            return
        super().update(dt)
        if self.world.path != self.sala:
            self._entrar()
        c = self.combate
        if " " in self.keys:
            c.atacar(self.pos, self.angle)
        c.actualizar(dt, self.pos)
        for e in c.enemigos:                        # no atravesar enemigos
            v = self.pos - e.pos
            d = np.linalg.norm(v)
            if e.vivo and 1e-6 < d < 0.5:
                self.pos = main.move(self.world.level, self.pos, v / d * (0.5 - d))
        self._sprites()
        for nombre, pos in c.eventos:
            self.audio.play(nombre, pos=pos)
        c.eventos.clear()
        self._objetivos()

    def _sprites(self):
        for e in self.combate.enemigos:
            e.sprite["glow"] = 2.0 if self.sentido > 0 and e.vivo else 0.0
            estado = e.estado if e.estado in ("ataca", "dolor", "muerto") else "quieto"
            e.sprite.update(name=f"{e.tipo}_{estado}", pos=e.pos.copy())
        vistos = [("bala_jugador" if b.del_jugador else "bala_enemiga", b.pos, 0.2)
                  for b in self.combate.balas]
        vistos += [("chispa", p, 0.5 if t > 0.1 else 0.12) for p, t in self.combate.efectos]
        for i, s in enumerate(self.ranuras):
            if i < len(vistos):
                nombre, pos, alto = vistos[i]
                s.update(name=nombre, pos=pos.copy(), width=alto, height=alto, z=0.45 - alto / 2, glow=1)
            else:
                s["height"] = 0.0

    def _objetivos(self):
        piso, _ = self.partida.ubicar(self.sala)
        llave = self.partida.llave_en.get(self.sala)
        if (llave is not None and piso.numero not in self.partida.llaves
                and np.linalg.norm(self.pos - llave) < 0.5):
            self.partida.llaves.add(piso.numero)
            for s in self.world.level.sprites:
                if s["name"] == "llave":
                    s["height"] = 0.0
            self.audio.play("clic")
        if self.partida.meta:
            ruta, meta = self.partida.meta
            if (self.sala == ruta and np.linalg.norm(self.pos - meta) < 0.5
                    and not any(e.vivo for e in self.combate.enemigos)):
                self.ganado = True
        for punto, destino in self.partida.escaleras.get(self.sala, []):
            if np.linalg.norm(self.pos - punto) < 0.5:
                self.partida.generar_piso(destino)
                self._cargar_piso()
                self.world.events.append(("teleport", None))
                break

    def _hud(self):
        piso, _ = self.partida.ubicar(self.sala)
        jefe = next((e for e in self.combate.enemigos if e.tipo == "jefe"), None)
        final = "Has muerto" if self.jugador.vida <= 0 else "Victoria" if self.ganado else None
        return self.hud.dibujar(self.jugador, self.last - self.start, piso.numero,
                                piso.numero in self.partida.llaves, jefe, final)
