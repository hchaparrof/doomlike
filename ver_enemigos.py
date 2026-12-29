"""Visor de enemigos:  python ver_enemigos.py
Ver cada tipo, rango y estado animado, girarlo y oír su voz."""
import math
from pathlib import Path

import numpy as np
import pygame

import arte
import voces
from bestiario import COLORES, CUADROS, FAUNA, TIPOS, VISTAS, nombres
from enemigos import Enemigo

W, H = 1100, 720


class Visor:
    def __init__(self):
        self.tipo, self.rango, self.estado, self.angulo, self.girar = "pistola", 0, "camina", 0.0, False
        self.lento, self.botones = False, []
        self.fuente, self.grande = pygame.font.Font(None, 24), pygame.font.Font(None, 34)
        try:
            pygame.mixer.init(frequency=44100, size=-16, channels=2, allowedchanges=0)
            self.sonidos = {}
        except pygame.error:
            self.sonidos = None

    def sonar(self, evento):
        if self.sonidos is None:
            return
        y = voces.onda(self.tipo, evento, 44100)
        self.sonidos[evento] = pygame.sndarray.make_sound(np.column_stack([y, y]))
        self.sonidos[evento].play()

    def boton(self, s, texto, x, y, ancho, accion, activo=False):
        r = pygame.Rect(x, y, ancho, 28)
        pygame.draw.rect(s, (90, 110, 150) if activo else (55, 58, 68), r, border_radius=5)
        img = self.fuente.render(texto, True, (240, 240, 240))
        s.blit(img, img.get_rect(center=r.center))
        self.botones.append((r, accion))

    def texto(self, s, t, x, y, fuente=None):
        s.blit((fuente or self.fuente).render(t, True, (220, 220, 220)), (x, y))

    def fijar(self, **k):
        for n, v in k.items():
            setattr(self, n, v)

    def dibujar(self, s, t):
        s.fill((22, 34, 44))
        self.botones = []
        pygame.draw.rect(s, (32, 35, 43), (0, 0, 260, H))
        for i, n in enumerate(n for n in TIPOS if not (Path(__file__).parent / "enemigo" / n).exists()):
            self.boton(s, n, 16, 16 + i * 32, 228, lambda n=n: self.fijar(tipo=n), n == self.tipo)
        for i in range(3):
            self.boton(s, f"rango {i + 1}", 16 + i * 78, 252, 72, lambda i=i: self.fijar(rango=i), i == self.rango)
        for i, e in enumerate(CUADROS):
            self.boton(s, e, 16 + i % 2 * 116, 292 + i // 2 * 32, 112, lambda e=e: self.fijar(estado=e), e == self.estado)
        self.boton(s, "girar", 16, 396, 112, lambda: self.fijar(girar=not self.girar), self.girar)
        self.boton(s, "lento", 132, 396, 112, lambda: self.fijar(lento=not self.lento), self.lento)
        for i, ev in enumerate(voces.EVENTOS):
            self.boton(s, f"oír {ev}", 16 + i % 2 * 116, 440 + i // 2 * 32, 112, lambda ev=ev: self.sonar(ev))
        d = TIPOS[self.tipo]
        pisos = ", ".join(str(p) for p, f in FAUNA.items() if self.tipo in f) or "jefe"
        for i, linea in enumerate((f"Vida {d.vida}   Daño {d.dano}", f"Velocidad {d.vel}   Giro {d.giro}",
                                   f"Alcance {d.alcance}   Aviso {d.aviso} s", f"Pisos: {pisos}")):
            self.texto(s, linea, 16, 552 + i * 26)

        # Vista grande: se usa la misma lógica de vistas que el juego
        e = Enemigo(self.tipo, (0, 0), self.rango)
        e.rumbo = np.array([-math.cos(self.angulo), math.sin(self.angulo)])
        e.anim, e.estado = self.estado, "dormido" if self.estado == "oculto" else "persigue"
        ciclo = t * (0.25 if self.lento else 1)
        e.tiempo, e.reloj = ciclo % 1.5, d.aviso * (1 - (ciclo % 1.0))
        e.crear_sprites()
        e.pintar(np.array([-3.0, 0.0]))
        for capa in (e.cuerpo, e.luz):
            if capa and capa["height"]:
                img = arte.cuadro(capa["name"])
                img = pygame.transform.flip(img, capa["width"] < 0, False)
                s.blit(pygame.transform.scale(img, (384, 384)), (488, 40))
        self.texto(s, e.cuerpo["name"], 290, 16, self.grande)
        self.texto(s, "Flechas izquierda y derecha: rotar", 290, 440)

        # Todos los cuadros
        lista = [n for n in nombres(self.tipo, self.rango)]
        for i, n in enumerate(lista):
            x, y = 290 + i % 12 * 66, 500 + i // 12 * 70
            pygame.draw.rect(s, (60, 66, 80) if n == e.cuerpo["name"] else (30, 46, 58), (x, y, 64, 64))
            s.blit(arte.cuadro(n), (x, y))
        self.texto(s, f"{len(lista)} cuadros ({', '.join(VISTAS)}: frente, lado, espalda)", 290, 474)


def main():
    pygame.init()
    s = pygame.display.set_mode((W, H))
    pygame.display.set_caption("Visor de enemigos")
    v, reloj = Visor(), pygame.time.Clock()
    while True:
        dt = reloj.tick(30) / 1000
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                return
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                for r, accion in v.botones:
                    if r.collidepoint(ev.pos):
                        accion()
                        break
        teclas = pygame.key.get_pressed()
        v.angulo += (teclas[pygame.K_RIGHT] - teclas[pygame.K_LEFT]) * 2.5 * dt + v.girar * dt
        v.dibujar(s, pygame.time.get_ticks() / 1000)
        pygame.display.flip()


if __name__ == "__main__":
    main()
