"""Game + partida: pisos, llaves, combate y HUD."""
import random

import numpy as np
import pygame

import main
import sonidos
from armas import ARMAS, Combate, Jugador
import arte
import sprites
import voces
from marioneta import crear
from krill import Banco
from pase_arma import PaseArma
from vista_arma import VistaArma
from decorado import adornar
from hud import H as H_HUD, W as W_HUD, Hud, PaseHud
from odio import TOPE, Odio
from inventario import MAX_BLOQUES, PISTAS, Mochila, crear_botin
from partida import Partida, aplicar_llave, dibujar_piso

_imagen = sprites.image
sprites.image = lambda n: arte.cuadro(n) or _imagen(n)    # cuadros dibujados por código
RANURAS = 48        # sprites reservados para balas y efectos

EXTRAS = ["bala_enemiga", "bala_jugador", "chispa", "percebe"]


BULTOS = 6          # sitios para bloques en el suelo de cada sala
NOMBRES_BOTIN = ["bulto_" + p.replace(" ", "_") for p in PISTAS] + ["krill"]


def sitios(malla, entrada, cuantos, rng):
    """Posiciones alcanzables, lejos de la puerta de entrada y entre sí."""
    malla.meta, malla.ultimo = None, 0
    malla.actualizar(entrada)
    celdas = (np.argwhere(np.isfinite(malla.dist) & malla.libre) + 0.5) * 0.25
    lejos = celdas[np.linalg.norm(celdas - entrada, axis=1) > 4.0].tolist()
    rng.shuffle(lejos)
    elegidos = []
    for p in map(np.array, lejos):
        if len(elegidos) == cuantos:
            break
        if all(np.linalg.norm(p - q) > 1.2 for q in elegidos):
            elegidos.append(p)
    return elegidos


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
        voces.registrar(self.audio)
        self.hud = Hud()
        pase = PaseHud(self.renderer.device, self.renderer.fmt)
        self.vista = VistaArma()
        pase_arma = PaseArma(self.renderer.device, self.renderer.fmt)
        dibujar_escena = self.renderer.draw

        def dibujar(target, *args):
            dibujar_escena(target, *args)
            if self.jugador.vida > 0 and not self.ganado:
                piso = self.partida.piso.numero       # más hondo, más azul y oscuro
                luz = tuple(np.interp(piso, (1, 5), par) for par in ((0.75, 0.2), (0.85, 0.3), (0.8, 0.45)))
                pase_arma.dibujar(target, args[0], self.vista, self.last - self.start,
                                  luz, self.renderer.agua)
            pase.dibujar(target, self._hud())
        self.renderer.draw = dibujar

        dibujar_sala = main.draw_minimap

        def minimapa(screen, level, pos, angle):
            if self.ver_piso:
                dibujar_piso(screen, self.partida, self.world.path)
                self._dibujar_odio(screen)
            else:
                dibujar_sala(screen, level, pos, angle)
        main.draw_minimap = minimapa
        self.ver_piso = False
        self._empezar(partida)

    sentido = 0.0

    def _dibujar_odio(self, screen):
        """Número de odio en las salas visitadas (misma disposición que dibujar_piso)."""
        piso = self.partida.piso
        xs, ys = [s.celda[0] for s in piso.salas], [s.celda[1] for s in piso.salas]
        paso = min(32, 210 // (max(max(xs) - min(xs), max(ys) - min(ys)) + 1))
        for numero, i in self.partida.visitadas:
            if numero == piso.numero and i in self.odio.salas:
                x, y = piso.salas[i].celda
                img = self.hud.chica.render(str(self.odio.salas[i]), False, (255, 255, 255))
                screen.blit(img, img.get_rect(center=((x - min(xs)) * paso + 10 + paso // 2,
                                                      (y - min(ys)) * paso + 10 + paso // 2)))

    def _sembrar(self):
        """La primera vez que se entra: coloca el botín de la sala."""
        _, i = self.partida.ubicar(self.sala)
        level = self.world.level
        level.sprites += [sprite(n, (0, 0)) for n in NOMBRES_BOTIN]     # ocultos: atlas
        ranuras = [sprite("krill", (0, 0)) for _ in range(BULTOS + 1)]
        level.sprites += ranuras
        rng = random.Random(f"{self.partida.seed}-{self.odio.numero}-{i}-sitios")
        bloques, krill = self.botin[0].get(i, []), self.botin[1].get(i)
        puntos = sitios(self.combate.malla, self.pos, len(bloques) + bool(krill), rng)
        azar = random.Random(f"{self.partida.seed}-{self.odio.numero}-{i}-decorado")
        adornar(level, sitios(self.combate.malla, self.pos, 2, azar), self.pos, azar)
        self.suelo[self.sala] = dict(
            ranuras=ranuras, bloques=[[b, p] for b, p in zip(bloques, puntos)],
            krill=[krill, puntos[-1]] if krill and len(puntos) > len(bloques) else None)
        self.renderer.cache.pop(id(level), None)
        self.renderer.sprite_buffers.pop(id(level), None)

    def _pintar_suelo(self):
        suelo = self.suelo[self.sala]
        cosas = [("bulto_" + b.pista.replace(" ", "_"), p, 0.4) for b, p in suelo["bloques"]]
        if suelo["krill"]:
            cosas.append(("krill", suelo["krill"][1], 0.3))
        for i, r in enumerate(suelo["ranuras"]):
            if i < len(cosas):
                n, p, alto = cosas[i]
                r.update(name=n, pos=p.copy(), width=alto, height=alto)
            else:
                r["height"] = 0.0

    def avisar(self, texto, segundos=4.0):
        self.mensaje, self.reloj_mensaje = texto, segundos
        print(texto)

    def _recoger(self):
        bloques = self.suelo[self.sala]["bloques"]
        cerca = [e for e in bloques if np.linalg.norm(self.pos - e[1]) < 0.9]
        if not cerca:
            return
        if self.mochila.recoger(cerca[0][0]):
            bloques.remove(cerca[0])
            self.audio.play("clic")
        else:
            self.avisar("Mochila llena: suelta con Z, X o C")
        self._pintar_suelo()

    def _soltar(self, i):
        bloques = self.suelo[self.sala]["bloques"]
        if len(bloques) >= BULTOS:
            return self.avisar("Aqui no cabe mas")
        b = self.mochila.soltar(i)
        if b:
            bloques.append([b, self.pos.copy()])
            self.audio.play("clic")
            self._pintar_suelo()

    def _botin(self, dt):
        """Krill del suelo, olor y entrega en el santuario de la entrada."""
        self.reloj_mensaje = max(0.0, self.reloj_mensaje - dt)
        suelo = self.suelo[self.sala]
        if suelo["krill"] and np.linalg.norm(self.pos - suelo["krill"][1]) < 0.6:
            self.mochila.krill += suelo["krill"][0]
            suelo["krill"] = None
            self.audio.play("clic")
        if self.mochila.olor() >= 2:
            self.combate._ruido(self.pos, self.mochila.olor())
        piso, i = self.partida.ubicar(self.sala)
        if piso.salas[i].tipo == "inicio" and self.mochila.bloques:
            cura, balas, texto = self.mochila.entregar()
            self.jugador.vida = min(100, self.jugador.vida + cura)
            self.jugador.municion["balas"] += balas
            self.avisar("Entregado: " + texto, 8.0)
        self._pintar_suelo()

    def _hud_botin(self, surf):
        x = W_HUD - 150
        for n in range(MAX_BLOQUES):
            y = 62 + n * 40
            pygame.draw.rect(surf, (0, 0, 0, 150), (x, y, 142, 37))
            if n < len(self.mochila.bloques):
                b = self.mochila.bloques[n]
                self.hud.texto(f"{'ZXC'[n]}  {b.pista}", (x + 4, y + 3), (240, 210, 120))
                self.hud.texto(", ".join(b.visibles) + " ??", (x + 4, y + 20), (220, 220, 220))
        self.hud.texto(f"Krill {self.mochila.krill}   olor {self.mochila.olor():.0f} m", (x, 46), (255, 150, 110))
        if self.reloj_mensaje:
            self.hud.texto(self.mensaje[:75], (8, H_HUD - 56), (255, 255, 180))

    def _empezar(self, partida):
        self.mochila, self.mensaje, self.reloj_mensaje = Mochila(), "", 0.0
        self.partida, self.jugador, self.ganado = partida, Jugador(), False
        self._cargar_piso()

    def _cargar_piso(self):
        # No se puede volver a subir: se descarta el piso anterior y sus recursos de GPU
        self.world.cache = {r: (n, []) for r, n in self.partida.niveles.items()}
        self.renderer.cache.clear()
        self.renderer.sprite_buffers.clear()
        self.salas, self.suelo = {}, {}
        self.odio = Odio(self.partida.piso, self.partida.piso.numero, self.partida.seed)
        print(f"Piso {self.odio.numero}: odio {self.odio.total}, {self.odio.base} por sala")
        self.botin = crear_botin(self.partida.piso, self.partida.piso.numero, self.partida.seed)
        self.world.load(self.partida.primera())
        self.pos, self.angle = self.world.level.start.copy(), self.world.level.angle
        self._entrar()

    def _preparar(self, ruta, level):
        """Una vez por sala: combate vacío y ranuras para balas y efectos."""
        _, i = self.partida.ubicar(ruta)
        ranuras = [sprite("chispa", (0, 0)) for _ in range(RANURAS)]
        level.sprites += [sprite(n, (0, 0)) for n in EXTRAS] + ranuras
        return Combate(level, [], self.jugador, seed=i), ranuras

    def _reforzar(self):
        """Al entrar: el odio que no tiene cuerpo se convierte en criaturas."""
        piso, i = self.partida.ubicar(self.sala)
        level, c = self.world.level, self.combate
        rng = random.Random(f"{self.partida.seed}-{piso.numero}-{i}-{len(c.enemigos)}")
        if piso.salas[i].tipo == "jefe":
            tipos = [] if c.enemigos else ["jefe"]
        else:
            ancho = np.ptp(level.a[:, 0])
            tope = TOPE["chica" if ancho < 12 else "mediana" if ancho < 21 else "grande"]
            tipos = self.odio.comprar(i, [e.tipo for e in c.enemigos if e.vivo], tope)
        if not tipos:
            return
        rango = self.odio.rango(i)
        nuevos = [crear(t, p, rango) for t, p in zip(tipos, sitios(c.malla, self.pos, len(tipos), rng))]
        registrados = {s["name"] for s in level.sprites}
        atlas = {n for e in nuevos for n in e.imagenes()} - registrados
        level.sprites += [sprite(n, (0, 0)) for n in sorted(atlas)]
        for e in nuevos:
            level.sprites += e.crear_sprites()
        c.enemigos += nuevos
        # La GPU fija atlas y nº de sprites al primer dibujo: hay que reconstruir
        self.renderer.cache.pop(id(level), None)
        self.renderer.sprite_buffers.pop(id(level), None)

    def _cobrar(self):
        """Traslada el odio de las criaturas recién muertas."""
        _, i = self.partida.ubicar(self.sala)
        for e in self.combate.enemigos:
            if not e.vivo and not getattr(e, "cobrado", False):
                e.cobrado = True
                self.odio.morir(i, e.tipo)
                self.renderer.particulas.emitir("sangre", e.pos)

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
        self._reforzar()
        if self.sala not in self.suelo:
            self._sembrar()
        self._pintar_suelo()
        if aplicar_llave(self.partida, self.sala, self.world.level):
            self.renderer.cache.pop(id(self.world.level), None)

    def on_key(self, event):
        key = event["key"].lower()
        if event["event_type"] == "key_down" and key not in self.keys:
            if key == "tab":
                self.ver_piso = not self.ver_piso
            elif key in ("z", "x", "c") and self.jugador.vida > 0:
                self._soltar("zxc".index(key))
            elif key == "e" and self.jugador.vida > 0:
                self._recoger()
            elif key == "h" and self.jugador.vida < 100 and self.mochila.gastar(10):
                self.jugador.vida = min(100, self.jugador.vida + 15)
            elif key == "q":
                self.jugador.cambiar()
            elif key in ("3", "4", "5", "6"):
                self.jugador.cambiar(["cuchillo", "pistola", "escopeta", "lanzador"][int(key) - 3])
            elif key == "t":
                self.vista.alternar_estilo()
            elif key == "r":
                from marioneta import compilar_efectos
                compilar_efectos()      # antes de que Game recargue los shaders
                self.vista.recargar()
            elif key == "f":
                self.sentido = 4.0
            elif key == "enter" and (self.jugador.vida <= 0 or self.ganado):
                self._empezar(Partida(random.randrange(10**6)))
        super().on_key(event)

    def update(self, dt):
        self.sentido = max(0.0, self.sentido - dt)
        if self.jugador.vida <= 0 or self.ganado:
            return
        antes, nivel = self.pos, self.world.level
        super().update(dt)
        if self.world.level is nivel:                  # el peso de la mochila frena
            self.pos = main.move(nivel, antes, (self.pos - antes) * self.mochila.velocidad())
        if self.world.path != self.sala:
            self._entrar()
        c = self.combate
        if " " in self.keys:
            if c.atacar(self.pos, self.angle):
                self.vista.disparar()
            elif self.jugador.espera <= 0:        # sin munición
                self.vista.vacio()
        c.actualizar(dt, self.pos)
        for e in c.enemigos:                        # no atravesar enemigos
            v = self.pos - e.pos
            d = np.linalg.norm(v)
            if e.vivo and 1e-6 < d < 0.5:
                self.pos = main.move(self.world.level, self.pos, v / d * (0.5 - d))
        self._cobrar()
        self._botin(dt)
        self._sprites()
        self._particulas()
        self._krill(dt)
        self._arma(dt, antes)
        for nombre, pos in c.eventos:
            self.audio.play(nombre, pos=pos)
        c.eventos.clear()
        self._objetivos()

    def _arma(self, dt, antes):
        """Anima el arma en pantalla y reparte sus sonidos y burbujas."""
        j, v = self.jugador, self.vista
        a = ARMAS[j.arma].municion
        cambia = v.nombre is not None and j.arma != (v.pedida or v.nombre)
        avance = float(np.linalg.norm(self.pos - antes))
        if avance > 0.5:                                   # teletransporte
            avance = 0.0
        giro = (self.angle - self.angulo_antes + np.pi) % (2 * np.pi) - np.pi
        self.angulo_antes = self.angle
        v.actualizar(dt, j.arma, j.municion[a] if a else None, avance, giro)
        if cambia:                                         # no se dispara mientras se cambia
            j.espera = max(j.espera, v.duracion(v.nombre, "guardar") + v.duracion(j.arma, "sacar"))
        for nombre in v.sonidos:
            self.audio.play(nombre)
        frente = np.array([np.cos(self.angle), np.sin(self.angle)])
        boca = self.pos + frente * 0.45 + np.array([-frente[1], frente[0]]) * 0.12
        for tipo, cantidad in v.mundo:
            self.renderer.particulas.emitir(tipo, boca, z=self.renderer.ojo - 0.08, cantidad=cantidad)
        v.sonidos.clear()
        v.mundo.clear()

    angulo_antes = 0.0

    def _sprites(self):
        for e in self.combate.enemigos:
            e.pintar(self.pos, self.sentido > 0)
        vistos = [("bala_jugador" if b.del_jugador else "bala_enemiga", b.pos, 0.2)
                  for b in self.combate.balas]
        vistos += [("chispa", p, 0.5 if t > 0.1 else 0.12) for p, t in self.combate.efectos]
        vistos += [("percebe", q[0], 0.1, q[2]) for q in self.combate.esquirlas]
        for i, s in enumerate(self.ranuras):
            if i < len(vistos):
                nombre, pos, alto, *z = vistos[i]
                s.update(name=nombre, pos=pos.copy(), width=alto, height=alto, z=z[0] if z else 0.45 - alto / 2, glow=0 if z else 1)
            else:
                s["height"] = 0.0

    def _particulas(self):
        """Impactos y estelas de proyectiles."""
        fx = self.renderer.particulas
        nuevos = {id(p): p for p, _ in self.combate.efectos}
        for clave, p in nuevos.items():
            if clave not in self.impactos:
                fx.emitir("chispa", p)
        self.impactos = set(nuevos)
        for b in self.combate.balas:
            fx.emitir("estela", b.pos)

    impactos = frozenset()

    def footsteps(self, distance):
        paso = self.walked + distance >= main.ZANCADA
        super().footsteps(distance)
        if paso:
            self.renderer.particulas.emitir("sedimento", self.pos)

    def _krill(self, dt):
        """Bancos de la sala: se crean al entrar por primera vez y se recuerdan."""
        piso, i = self.partida.ubicar(self.sala)
        clave = (self.partida.seed, piso.numero, i)
        if clave not in self.bancos:
            tipo = piso.salas[i].tipo
            rng = random.Random(f"{clave}-krill")
            cuantos = 1 if tipo == "inicio" else 0 if tipo == "jefe" else rng.choice((0, 1, 1, 2))
            self.bancos[clave] = [Banco(p, rng.randint(6, 14), rng)
                                  for p in sitios(self.combate.malla, self.pos, cuantos, rng)]
        for b in self.bancos[clave]:
            n = b.actualizar(dt, self.world.level, self.pos, self.combate.balas)
            if n:
                self.mochila.krill += n
                self.audio.play("clic")
        self.renderer.particulas.bancos = [b.datos() for b in self.bancos[clave]]

    bancos = {}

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
        self.hud.mostrar_arma = not (self.vista.tiene(self.jugador.arma) or self.vista.modelo)
        surf = self.hud.dibujar(self.jugador, self.last - self.start, piso.numero,
                                piso.numero in self.partida.llaves, jefe, final)
        sala = self.partida.ubicar(self.sala)[1]
        self.hud.texto(f"Odio aqui: {self.odio.salas.get(sala, 0)}", (W_HUD - 110, 26), (240, 110, 90))
        self._hud_botin(surf)
        return surf
